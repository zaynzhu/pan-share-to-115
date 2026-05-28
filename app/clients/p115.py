from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, Dict, Optional

from p115client import P115Client


logger = logging.getLogger(__name__)


@dataclass
class UploadResult:
    reused: bool = False
    uploaded: bool = False
    error: str = ""

    @property
    def ok(self) -> bool:
        return self.reused or self.uploaded


def build_client(cookie: str) -> P115Client:
    if not cookie:
        raise ValueError("P115_COOKIE is required")
    return P115Client(cookie)


def _check_response(result: dict) -> tuple[bool, str]:
    if result.get("error"):
        return False, str(result.get("error"))
    status = result.get("status")
    if status == 2:
        return True, ""
    if status == 1:
        return True, ""
    if result.get("reuse"):
        return True, ""
    data = result.get("data") or {}
    if isinstance(data, dict) and data.get("status") == 2:
        return True, ""
    return False, str(result.get("error_msg") or result.get("message") or "unknown error")


def upload_init_fast(
    client: P115Client,
    file_sha1: str,
    file_size: int,
    file_name: str,
    parent_id: str,
    head_sha1: Optional[str],
) -> UploadResult:
    try:
        result = client.upload_init({
            "filesha1": file_sha1,
            "filesize": file_size,
            "filename": file_name,
            "target": "U_1_" + str(parent_id),
            "fileid": file_sha1,
        })
        ok, err = _check_response(result)
        if ok:
            return UploadResult(reused=True)
        return UploadResult(error=err)
    except Exception as exc:
        logger.debug("upload_init failed: %s", exc)
        return UploadResult(error=str(exc))


def upload_file(
    client: P115Client,
    file_data: bytes,
    file_name: str,
    file_size: int,
    parent_id: str,
    sha1: str,
    head_sha1: Optional[str] = None,
) -> UploadResult:
    result = upload_init_fast(client, sha1, file_size, file_name, parent_id, head_sha1)
    if result.ok:
        return result

    try:
        resp = client.upload_file(
            file=file_data,
            pid=parent_id,
            filename=file_name,
            filesha1=sha1,
            filesize=file_size,
            endpoint="https://oss-cn-shenzhen.aliyuncs.com",
        )
        ok, err = _check_response(resp)
        if ok:
            return UploadResult(uploaded=True)
        return UploadResult(error=err)
    except Exception as exc:
        logger.error("upload_file failed for %s: %s", file_name, exc)
        return UploadResult(error=str(exc))
