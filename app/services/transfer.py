from __future__ import annotations

import logging
from typing import List, Optional

import httpx

from ..clients.p115 import build_client as build_p115_client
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
    if compute_hash in ("auto", "download") and item.download_url:
        with http.stream("GET", item.download_url) as resp:
            resp.raise_for_status()
            sha1, head_sha1 = sha1_and_head_sha1(resp.iter_bytes())
            item.sha1 = item.sha1 or sha1
            item.head_sha1 = item.head_sha1 or head_sha1
            if item.size <= 0:
                item.size = int(resp.headers.get("Content-Length", "0") or 0)
        return item
    return item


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

        for item in items:
            try:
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

                reuse = upload_init_fast(
                    p115,
                    file_sha1=item.sha1,
                    file_size=item.size,
                    file_name=item.name,
                    parent_id=req.target_dir_id,
                    head_sha1=item.head_sha1,
                )
                if reuse:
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
                else:
                    results.append(
                        TransferItemResult(
                            name=item.name,
                            size=item.size,
                            status="failed",
                            message="Fast upload not reused (hash mismatch or API mismatch)",
                            sha1=item.sha1,
                            head_sha1=item.head_sha1,
                            md5=item.md5,
                            file_id=item.file_id,
                        )
                    )
                    failed += 1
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
