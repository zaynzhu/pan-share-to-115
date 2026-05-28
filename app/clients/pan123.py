from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

import httpx

from ..core.types import ShareFile, pick_hashes


class Pan123Client:
    def __init__(self, http: httpx.Client, cookie: str = "") -> None:
        self.http = http
        self.base = "https://www.123pan.com/b/api"
        self.cookie = cookie

    def _headers(self) -> Dict[str, str]:
        headers: Dict[str, str] = {}
        if self.cookie:
            headers["Cookie"] = self.cookie
        return headers

    @staticmethod
    def parse_share_key(share_url: str) -> str:
        share_url = share_url.strip()
        m = re.search(r"/s/([A-Za-z0-9]+)", share_url)
        if m:
            return m.group(1)
        m = re.search(r"shareKey=([A-Za-z0-9]+)", share_url)
        if m:
            return m.group(1)
        return share_url

    def get_share_info(self, share_key: str, page: int = 1, page_size: int = 100) -> Dict[str, Any]:
        url = f"{self.base}/share/get"
        params = {"shareKey": share_key, "page": page, "pageSize": page_size}
        resp = self.http.get(url, params=params, headers=self._headers())
        resp.raise_for_status()
        return resp.json()

    def get_download_info(self, share_key: str, file_id: str, s3_key_flag: Optional[str] = None) -> Dict[str, Any]:
        url = f"{self.base}/share/download/info"
        params: Dict[str, Any] = {"shareKey": share_key, "fileId": file_id}
        if s3_key_flag:
            params["S3KeyFlag"] = s3_key_flag
        resp = self.http.get(url, params=params, headers=self._headers())
        resp.raise_for_status()
        return resp.json()

    def list_files(self, share_url: str) -> List[ShareFile]:
        share_key = self.parse_share_key(share_url)
        page = 1
        items: List[ShareFile] = []
        while True:
            data = self.get_share_info(share_key, page=page)
            raw_list = (
                data.get("data", {}).get("list")
                or data.get("data", {}).get("files")
                or data.get("list")
                or []
            )
            for entry in raw_list:
                hashes = pick_hashes(entry)
                file_id = str(entry.get("FileId") or entry.get("fileId") or entry.get("id") or "")
                name = str(entry.get("FileName") or entry.get("fileName") or entry.get("name") or "")
                size = int(entry.get("Size") or entry.get("size") or 0)
                is_folder = bool(entry.get("IsFolder") or entry.get("isFolder") or entry.get("type") == 1)
                extra = {**entry, "_share_key": share_key}
                items.append(
                    ShareFile(
                        name=name,
                        size=size,
                        is_folder=is_folder,
                        file_id=file_id,
                        sha1=hashes["sha1"],
                        head_sha1=hashes["head_sha1"],
                        md5=hashes["md5"] or entry.get("Etag") or entry.get("etag"),
                        download_url=None,
                        extra=extra,
                    )
                )
            has_more = data.get("data", {}).get("HasNext") or data.get("data", {}).get("hasNext")
            if not has_more:
                break
            page += 1
        return items

    def resolve_download_url(self, item: ShareFile) -> Optional[str]:
        share_key = item.extra.get("_share_key")
        s3_key_flag = item.extra.get("S3KeyFlag") or item.extra.get("s3KeyFlag")
        if not share_key or not item.file_id:
            return None
        try:
            info = self.get_download_info(share_key, item.file_id, s3_key_flag=s3_key_flag)
            return (
                info.get("data", {}).get("DownloadUrl")
                or info.get("data", {}).get("downloadUrl")
                or info.get("DownloadUrl")
                or info.get("downloadUrl")
            )
        except Exception:
            return None
