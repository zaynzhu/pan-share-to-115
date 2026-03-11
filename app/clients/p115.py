from __future__ import annotations

import inspect
from typing import Any, Dict, Optional

from p115client import P115Client


def build_client(cookie: str) -> P115Client:
    if not cookie:
        raise ValueError("P115_COOKIE is required")
    return P115Client(cookie)


def _extract_reuse(result: Any) -> bool:
    if isinstance(result, dict):
        for key in ("reuse", "is_reuse", "reused", "exists"):
            if key in result:
                return bool(result.get(key))
        data = result.get("data") or {}
        for key in ("reuse", "is_reuse", "reused", "exists"):
            if key in data:
                return bool(data.get(key))
    if hasattr(result, "reuse"):
        return bool(getattr(result, "reuse"))
    return False


def _call_with_signature(fn, args: Dict[str, Any]) -> Any:
    sig = inspect.signature(fn)
    kwargs: Dict[str, Any] = {}
    for name, param in sig.parameters.items():
        if name in args and args[name] is not None:
            kwargs[name] = args[name]
        elif param.default is inspect._empty and name in args and args[name] is None:
            kwargs[name] = args[name]
    try:
        return fn(**kwargs)
    except TypeError:
        return None


def upload_init_fast(
    client: P115Client,
    file_sha1: str,
    file_size: int,
    file_name: str,
    parent_id: str,
    head_sha1: Optional[str],
) -> bool:
    args = {
        "filesha1": file_sha1,
        "file_sha1": file_sha1,
        "sha1": file_sha1,
        "filesize": file_size,
        "file_size": file_size,
        "size": file_size,
        "filename": file_name,
        "file_name": file_name,
        "name": file_name,
        "parent_id": parent_id,
        "cid": parent_id,
        "file_sha1_1k": head_sha1,
        "sha1_1k": head_sha1,
        "head_sha1": head_sha1,
    }

    if hasattr(client, "upload_init"):
        result = _call_with_signature(client.upload_init, args)
        if result is not None:
            return _extract_reuse(result)

    if hasattr(client, "tool") and hasattr(client.tool, "upload_init"):
        result = _call_with_signature(client.tool.upload_init, args)
        if result is not None:
            return _extract_reuse(result)

    try:
        from p115client.tool.upload import upload_init as upload_init_fn

        sig = inspect.signature(upload_init_fn)
        call_args: Dict[str, Any] = {}
        for name in sig.parameters:
            if name == "client":
                call_args[name] = client
            elif name in args and args[name] is not None:
                call_args[name] = args[name]
        result = upload_init_fn(**call_args)
        return _extract_reuse(result)
    except Exception:
        return False
