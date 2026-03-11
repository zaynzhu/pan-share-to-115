from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

import httpx

from ..core.types import ShareFile, pick_hashes


class QuarkClient:
    def __init__(self, http: httpx.Client, cookie: str = "") -> None:
        self.http = http
        self.base = "https://drive.quark.cn/1/clouddrive/share"
        self.cookie = cookie

    def _headers(self) -> Dict[str, str]:
        headers: Dict[str, str] = {}
        if self.cookie:
            headers["Cookie"] = self.cookie
        headers["Origin"] = "https://pan.quark.cn"
        headers["Referer"] = "https://pan.quark.cn/"
        return headers

    @staticmethod
    def parse_share_id(share_url: str) -> str:
        share_url = share_url.strip()
        m = re.search(r"/s/([A-Za-z0-9]+)", share_url)
        if m:
            return m.group(1)
        m = re.search(r"pwd_id=([A-Za-z0-9]+)", share_url)
        if m:
            return m.group(1)
        return share_url

    def get_stoken(self, share_id: str, access_code: Optional[str]) -> str:
        url = f"{self.base}/sharepage/token"
        payload = {"pwd_id": share_id}
        if access_code:
            payload["passcode"] = access_code
        resp = self.http.post(url, json=payload, headers=self._headers())
        resp.raise_for_status()
        data = resp.json()
        stoken = data.get("data", {}).get("stoken") or data.get("stoken")
        if not stoken:
            raise ValueError("Failed to get Quark stoken")
        return stoken

    def list_files(self, share_url: str, access_code: Optional[str]) -> List[ShareFile]:
        share_id = self.parse_share_id(share_url)
        stoken = self.get_stoken(share_id, access_code)
        page = 1
        items: List[ShareFile] = []
        while True:
            url = f"{self.base}/sharepage/detail"
            params = {
                "pwd_id": share_id,
                "stoken": stoken,
                "pdir_fid": "0",
                "page": page,
                "size": 200,
                "force": 0,
            }
            resp = self.http.get(url, params=params, headers=self._headers())
            resp.raise_for_status()
            data = resp.json()
            raw_list = data.get("data", {}).get("list") or data.get("data", {}).get("file_list") or []
            for entry in raw_list:
                hashes = pick_hashes(entry)
                obj = entry.get("obj_file") or {}
                if obj:
                    obj_hashes = pick_hashes(obj)
                    hashes["sha1"] = hashes["sha1"] or obj_hashes["sha1"]
                    hashes["head_sha1"] = hashes["head_sha1"] or obj_hashes["head_sha1"]
                    hashes["md5"] = hashes["md5"] or obj_hashes["md5"]
                file_id = str(entry.get("fid") or entry.get("file_id") or entry.get("id") or "")
                name = str(entry.get("file_name") or entry.get("name") or "")
                size = int(entry.get("size") or entry.get("file_size") or 0)
                is_folder = bool(entry.get("dir") or entry.get("is_dir") or entry.get("isFolder"))
                items.append(
                    ShareFile(
                        name=name,
                        size=size,
                        is_folder=is_folder,
                        file_id=file_id,
                        sha1=hashes["sha1"],
                        head_sha1=hashes["head_sha1"],
                        md5=hashes["md5"],
                        download_url=entry.get("download_url") or entry.get("downloadUrl"),
                        extra=entry,
                    )
                )
            has_more = data.get("data", {}).get("has_more")
            if not has_more:
                break
            page += 1
        return items
