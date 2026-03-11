from __future__ import annotations

from typing import List, Literal, Optional

from pydantic import BaseModel, Field


class TransferRequest(BaseModel):
    source: Literal["123", "quark", "tianyi"]
    share_url: str
    access_code: Optional[str] = None
    target_dir_id: str = "0"
    compute_hash: Literal["auto", "download", "none"] = "auto"
    dry_run: bool = False
    include_folders: bool = False
    max_files: int = 0


class TransferItemResult(BaseModel):
    name: str
    size: int
    status: str
    message: str = ""
    sha1: Optional[str] = None
    head_sha1: Optional[str] = None
    md5: Optional[str] = None
    file_id: Optional[str] = None


class TransferResponse(BaseModel):
    source: str
    total: int
    succeeded: int
    failed: int
    items: List[TransferItemResult] = Field(default_factory=list)
