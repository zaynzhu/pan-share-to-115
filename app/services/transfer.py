from __future__ import annotations

import logging
import time
from typing import Any, List, Optional

import httpx

from ..clients.p115 import build_client as build_p115_client
from ..clients.p115 import upload_file as p115_upload_file
from ..clients.p115 import upload_init_fast
from ..clients.pan123 import Pan123Client
from ..clients.quark import QuarkClient
from ..clients.tianyi import TianyiClient
from ..core.hash import sha1_and_head_sha1
from ..core.http import build_client
from ..core.settings import Settings
from ..core.types import ShareFile
from ..models import TransferItemResult, TransferRequest, TransferResponse


logger = logging.getLogger(__name__)


def _resolve_hashes(
    item: ShareFile,
    http: httpx.Client,
    compute_hash: str,
) -> ShareFile:
    if item.sha1 and item.head_sha1:
        return item
    if compute_hash == "none":
        return item
    if item.download_url:
        with http.stream("GET", item.download_url) as resp:
            resp.raise_for_status()
            sha1, head_sha1 = sha1_and_head_sha1(resp.iter_bytes())
            item.sha1 = item.sha1 or sha1
            item.head_sha1 = item.head_sha1 or head_sha1
            if item.size <= 0:
                item.size = int(resp.headers.get("Content-Length", "0") or 0)
        return item
    if compute_hash == "download":
        raise ValueError(f"No download URL available for {item.name}; cannot compute hash")
    return item


def _ensure_download_url(item: ShareFile, source: str, source_client: Any) -> None:
    if item.download_url:
        return
    if source == "123" and isinstance(source_client, Pan123Client):
        item.download_url = source_client.resolve_download_url(item)


def _filter_items(items: List[ShareFile], include_folders: bool, max_files: int) -> List[ShareFile]:
    filtered = [i for i in items if include_folders or not i.is_folder]
    if max_files and max_files > 0:
        return filtered[:max_files]
    return filtered


def _get_source_client(source: str, http: httpx.Client, settings: Settings):
    if source == "123":
        return Pan123Client(http, cookie=settings.pan123_cookie)
    if source == "quark":
        return QuarkClient(http, cookie=settings.quark_cookie)
    if source == "tianyi":
        return TianyiClient(http, cookie=settings.tianyi_cookie, browser_id=settings.browser_id)
    raise ValueError(f"Unsupported source: {source}")


def _download_file(http: httpx.Client, url: str) -> bytes:
    resp = http.get(url)
    resp.raise_for_status()
    return resp.content


def run_transfer(req: TransferRequest, settings: Settings) -> TransferResponse:
    with build_client(settings) as http:
        source_client = _get_source_client(req.source, http, settings)

        if req.source == "123":
            items = source_client.list_files(req.share_url)
        else:
            items = source_client.list_files(req.share_url, req.access_code)

        items = _filter_items(items, include_folders=req.include_folders, max_files=req.max_files)

        results: List[TransferItemResult] = []
        succeeded = 0
        failed = 0

        p115 = None
        if not req.dry_run:
            p115 = build_p115_client(settings.p115_cookie)

        upload_count = 0
        for item in items:
            try:
                _ensure_download_url(item, req.source, source_client)
                item = _resolve_hashes(item, http, req.compute_hash)

                if req.dry_run:
                    results.append(
                        TransferItemResult(
                            name=item.name,
                            size=item.size,
                            status="dry_run",
                            message="Skipped upload (dry_run)",
                            sha1=item.sha1,
                            head_sha1=item.head_sha1,
                            md5=item.md5,
                            file_id=item.file_id,
                        )
                    )
                    succeeded += 1
                    continue

                if not item.sha1:
                    raise ValueError("Missing SHA1; enable download hash or provide hash in source")

                fast_result = upload_init_fast(
                    p115,
                    file_sha1=item.sha1,
                    file_size=item.size,
                    file_name=item.name,
                    parent_id=req.target_dir_id,
                    head_sha1=item.head_sha1,
                )

                if fast_result.reused:
                    results.append(
                        TransferItemResult(
                            name=item.name,
                            size=item.size,
                            status="ok",
                            message="Fast upload reuse succeeded",
                            sha1=item.sha1,
                            head_sha1=item.head_sha1,
                            md5=item.md5,
                            file_id=item.file_id,
                        )
                    )
                    succeeded += 1
                    continue

                if not item.download_url:
                    _ensure_download_url(item, req.source, source_client)

                if not item.download_url:
                    raise ValueError(
                        "Fast upload failed and no download URL available for real upload"
                    )

                if settings.max_file_size > 0 and item.size > settings.max_file_size:
                    raise ValueError(
                        f"File size {item.size} exceeds MAX_FILE_SIZE {settings.max_file_size}"
                    )

                if upload_count > 0 and settings.upload_delay > 0:
                    logger.info("Rate limit: waiting %.1fs...", settings.upload_delay)
                    time.sleep(settings.upload_delay)

                logger.info("Downloading %s for real upload...", item.name)
                file_data = _download_file(http, item.download_url)

                if not item.sha1 or not item.head_sha1:
                    sha1, head_sha1 = sha1_and_head_sha1(
                        iter([file_data]), head_size=min(256 * 1024, len(file_data))
                    )
                    item.sha1 = item.sha1 or sha1
                    item.head_sha1 = item.head_sha1 or head_sha1
                    item.size = len(file_data)

                upload_result = p115_upload_file(
                    p115,
                    file_data=file_data,
                    file_name=item.name,
                    file_size=item.size,
                    parent_id=req.target_dir_id,
                    sha1=item.sha1,
                    head_sha1=item.head_sha1,
                )

                if upload_result.ok:
                    upload_count += 1
                    results.append(
                        TransferItemResult(
                            name=item.name,
                            size=item.size,
                            status="ok",
                            message="Real upload succeeded" if upload_result.uploaded else "Fast upload reuse succeeded",
                            sha1=item.sha1,
                            head_sha1=item.head_sha1,
                            md5=item.md5,
                            file_id=item.file_id,
                        )
                    )
                    succeeded += 1
                else:
                    raise ValueError(f"Upload failed: {upload_result.error}")

            except Exception as exc:
                logger.exception("Transfer failed for %s", item.name)
                results.append(
                    TransferItemResult(
                        name=item.name,
                        size=item.size,
                        status="failed",
                        message=str(exc),
                        sha1=item.sha1,
                        head_sha1=item.head_sha1,
                        md5=item.md5,
                        file_id=item.file_id,
                    )
                )
                failed += 1

        return TransferResponse(
            source=req.source,
            total=len(items),
            succeeded=succeeded,
            failed=failed,
            items=results,
        )
