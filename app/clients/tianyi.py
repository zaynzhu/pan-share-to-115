from __future__ import annotations

import random
import re
import time
from typing import Any, Dict, List, Optional

import httpx

from ..core.types import ShareFile, pick_hashes


class TianyiClient:
    def __init__(self, http: httpx.Client, cookie: str = "", browser_id: str = "") -> None:
        self.http = http
        self.cookie = cookie
        self.browser_id = browser_id or self._random_browser_id()

    def _headers(self) -> Dict[str, str]:
        headers: Dict[str, str] = {
            "browser-id": self.browser_id,
            "Referer": "https://cloud.189.cn/",
        }
        if self.cookie:
            headers["Cookie"] = self.cookie
        return headers

    @staticmethod
    def _random_browser_id() -> str:
        seed = f"{time.time()}-{random.random()}"
        return str(abs(hash(seed)))

    @staticmethod
    def parse_share_code(share_url: str) -> str:
        share_url = share_url.strip()
        m = re.search(r"code=([A-Za-z0-9]+)", share_url)
        if m:
            return m.group(1)
        m = re.search(r"/t/([A-Za-z0-9]+)", share_url)
        if m:
            return m.group(1)
        return share_url

    def get_share_info(self, share_code: str) -> Dict[str, Any]:
        url = "https://cloud.189.cn/api/open/share/getShareInfoByCodeV2.action"
        params = {"shareCode": share_code, "noCache": random.random()}
        resp = self.http.get(url, params=params, headers=self._headers())
        resp.raise_for_status()
        return resp.json()

    def list_share_dir(
        self,
        share_id: str,
        file_id: str,
        share_mode: str,
        access_code: str = "",
        page_num: int = 1,
        page_size: int = 60,
    ) -> Dict[str, Any]:
        url = "https://cloud.189.cn/api/open/share/listShareDir.action"
        params = {
            "noCache": random.random(),
            "pageNum": page_num,
            "pageSize": page_size,
            "fileId": file_id,
            "shareDirFileId": file_id,
            "isFolder": "true",
            "shareId": share_id,
            "shareMode": share_mode,
            "iconOption": 5,
            "orderBy": "lastOpTime",
            "descending": "true",
            "accessCode": access_code or "",
        }
        resp = self.http.get(url, params=params, headers=self._headers())
        resp.raise_for_status()
        return resp.json()

    def list_files(self, share_url: str, access_code: Optional[str]) -> List[ShareFile]:
        share_code = self.parse_share_code(share_url)
        info = self.get_share_info(share_code)
        data = info.get("data") or info
        share_id = str(data.get("shareId") or data.get("shareID") or "")
        file_id = str(data.get("fileId") or data.get("fileID") or "")
        share_mode = str(data.get("shareMode") or "3")
        if not share_id or not file_id:
            raise ValueError("Failed to resolve Tianyi shareId/fileId")
        page = 1
        items: List[ShareFile] = []
        while True:
            listing = self.list_share_dir(
                share_id=share_id,
                file_id=file_id,
                share_mode=share_mode,
                access_code=access_code or "",
                page_num=page,
            )
            raw_list = listing.get("data", {}).get("fileList") or listing.get("data", {}).get("list") or []
            for entry in raw_list:
                hashes = pick_hashes(entry)
                file_id = str(entry.get("fileId") or entry.get("fileID") or entry.get("id") or "")
                name = str(entry.get("fileName") or entry.get("name") or "")
                size = int(entry.get("fileSize") or entry.get("size") or 0)
                is_folder = bool(entry.get("isFolder") or entry.get("is_dir") or entry.get("fileType") == 1)
                items.append(
                    ShareFile(
                        name=name,
                        size=size,
                        is_folder=is_folder,
                        file_id=file_id,
                        sha1=hashes["sha1"],
                        head_sha1=hashes["head_sha1"],
                        md5=hashes["md5"],
                        download_url=entry.get("downloadUrl") or entry.get("download_url"),
                        extra=entry,
                    )
                )
            page_count = listing.get("data", {}).get("pageCount") or 1
            if page >= int(page_count):
                break
            page += 1
        return items
