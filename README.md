# Pan Share to 115 (FastAPI)

Minimal service: take share links from 123/Quark/Tianyi, resolve file hashes, and fast-upload to 115.

## Features

- Sources: `123`, `quark`, `tianyi` share links
- Target: 115 fast upload via `p115client`
- Hash strategy: use source-provided SHA1/HeadSHA1, or stream download to compute
- Docker-ready FastAPI service

## Quick Start

```bash
pip install -r requirements.txt
export P115_COOKIE="YOUR_115_COOKIE"
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## Environment Variables

- `P115_COOKIE` (required): 115 cookie string
- `PAN123_COOKIE` (optional): 123 cookie for share APIs if needed
- `QUARK_COOKIE` (optional): Quark cookie if needed
- `TIANYI_COOKIE` (optional): Tianyi cookie if needed
- `BROWSER_ID` (optional): Tianyi `browser-id` header value
- `USER_AGENT` (optional): override default UA
- `DOWNLOAD_TIMEOUT` (optional, seconds): default 300

Example:

```bash
export P115_COOKIE="UID=...; CID=...; SEID=..."
```

## API

### `POST /transfer`

```json
{
  "source": "tianyi",
  "share_url": "https://cloud.189.cn/web/share?code=xxxx",
  "access_code": "",
  "target_dir_id": "0",
  "compute_hash": "auto",
  "dry_run": false,
  "include_folders": false,
  "max_files": 0
}
```

Response includes per-file status and hash info.

## Docker

```bash
docker build -t pan-share-to-115 .
docker run -p 8000:8000 -e P115_COOKIE="..." pan-share-to-115
```

## Notes

- Tianyi share endpoints used:
  - `https://cloud.189.cn/api/open/share/getShareInfoByCodeV2.action`
  - `https://cloud.189.cn/api/open/share/listShareDir.action`
- 123 share endpoints used:
  - `https://www.123pan.com/b/api/share/get`
  - `https://www.123pan.com/b/api/share/download/info`
- Quark share endpoints used:
  - `https://drive.quark.cn/1/clouddrive/share/sharepage/token`
  - `https://drive.quark.cn/1/clouddrive/share/sharepage/detail`

If any provider changes parameters or response fields, update the parsing in `app/clients/`.
