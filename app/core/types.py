from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Optional


@dataclass
class ShareFile:
    name: str
    size: int
    is_folder: bool
    file_id: str
    sha1: Optional[str] = None
    head_sha1: Optional[str] = None
    md5: Optional[str] = None
    download_url: Optional[str] = None
    extra: Dict[str, Any] = field(default_factory=dict)


def pick_hashes(data: Dict[str, Any]) -> Dict[str, Optional[str]]:
    candidates = {
        "sha1": None,
        "head_sha1": None,
        "md5": None,
    }
    for key, value in data.items():
        if value is None:
            continue
        key_l = key.lower()
        if candidates["sha1"] is None and "sha1" in key_l:
            candidates["sha1"] = str(value)
        if candidates["head_sha1"] is None and ("sha1_1k" in key_l or "head" in key_l):
            candidates["head_sha1"] = str(value)
        if candidates["md5"] is None and "md5" in key_l:
            candidates["md5"] = str(value)
    return candidates
