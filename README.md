<div align="center">

# 📤 Pan Share to 115

Transfer files from 123/Quark/Tianyi cloud shares to 115 with fast upload and real upload fallback.

[中文](README_CN.md)

</div>

<div align="center">

![License](https://img.shields.io/github/license/zaynzhu/pan-share-to-115?style=for-the-badge)
![Stars](https://img.shields.io/github/stars/zaynzhu/pan-share-to-115?style=for-the-badge)
![Last Commit](https://img.shields.io/github/last-commit/zaynzhu/pan-share-to-115?style=for-the-badge)
![Issues](https://img.shields.io/github/issues/zaynzhu/pan-share-to-115?style=for-the-badge)

</div>

---

> [!TIP]
> A FastAPI service that takes share links from Chinese cloud providers (123 Pan, Quark, Tianyi),
> resolves file hashes, and transfers to 115 cloud storage. Supports fast upload (instant transfer
> when 115 already has the file) with automatic fallback to real download-and-upload.

## ✨ Features

- **Three Sources** — 123 Pan, Quark, and Tianyi share link support
- **Fast Upload** — SHA1-based instant transfer when 115 already has the file
- **Real Upload Fallback** — Downloads from source and uploads to 115 when fast upload fails
- **Hash Resolution** — Uses source-provided SHA1, or streams download to compute
- **API Key Auth** — Optional `X-API-Key` header authentication
- **Docker Ready** — Single container deployment with environment variables
- **Dry Run Mode** — Preview what would be transferred without actually uploading

## 🚀 Quick Start

### Step 1: Get your 115 cookie

Log in to [115.com](https://115.com) in your browser, open DevTools (F12) → Application → Cookies, and copy the full cookie string (must contain `UID=`, `CID=`, `SEID=`).

### Step 2: Configure

```bash
git clone https://github.com/zaynzhu/pan-share-to-115.git
cd pan-share-to-115
cp .env.example .env
```

Edit `.env` and fill in your 115 cookie:

```
P115_COOKIE=UID=xxx; CID=xxx; SEID=xxx
```

### Step 3: Install and run

```bash
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### Step 4: Test with dry run

Always test with `dry_run: true` first — it lists files without uploading:

```bash
curl -X POST http://localhost:8000/transfer \
  -H "Content-Type: application/json" \
  -d '{
    "source": "tianyi",
    "share_url": "https://cloud.189.cn/web/share?code=xxxx",
    "dry_run": true
  }'
```

Once the file list looks correct, set `dry_run` to `false` to actually transfer.

### Step 5: Set up API key (recommended)

Add to `.env`:

```
API_KEY=my-secret-123
```

Then include the header in requests:

```bash
curl -X POST http://localhost:8000/transfer \
  -H "Content-Type: application/json" \
  -H "X-API-Key: my-secret-123" \
  -d '{"source": "tianyi", "share_url": "..."}'
```

## 📦 Installation

### From Source

```bash
git clone https://github.com/zaynzhu/pan-share-to-115.git
cd pan-share-to-115
pip install -r requirements.txt
```

### Docker

```bash
docker build -t pan-share-to-115 .
docker run -p 8000:8000 -e P115_COOKIE="..." pan-share-to-115
```

### Requirements

- Python >= 3.11
- A 115 cloud account (cookie required)

## 💡 Usage

### Transfer from Tianyi Share

```bash
curl -X POST http://localhost:8000/transfer \
  -H "Content-Type: application/json" \
  -d '{
    "source": "tianyi",
    "share_url": "https://cloud.189.cn/web/share?code=ABC123",
    "access_code": "",
    "target_dir_id": "0"
  }'
```

### Transfer from Quark Share

```bash
curl -X POST http://localhost:8000/transfer \
  -H "Content-Type: application/json" \
  -d '{
    "source": "quark",
    "share_url": "https://pan.quark.cn/s/abc123",
    "access_code": "提取码"
  }'
```

### Dry Run (Preview Only)

Set `dry_run: true` to see what would be transferred without actually uploading:

```json
{
  "source": "123",
  "share_url": "https://www.123pan.com/s/abc123",
  "dry_run": true
}
```

## 🔧 Configuration

### Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `P115_COOKIE` | Yes | 115 cloud cookie string |
| `PAN123_COOKIE` | No | 123 Pan cookie for share APIs |
| `QUARK_COOKIE` | No | Quark cookie for share APIs |
| `TIANYI_COOKIE` | No | Tianyi cookie for share APIs |
| `BROWSER_ID` | No | Tianyi `browser-id` header value |
| `USER_AGENT` | No | Override default User-Agent |
| `DOWNLOAD_TIMEOUT` | No | Download timeout in seconds (default: 300) |
| `API_KEY` | No | If set, requires `X-API-Key` header on `/transfer` |
| `UPLOAD_DELAY` | No | Seconds between real uploads for rate limiting (default: 5.0) |
| `MAX_FILE_SIZE` | No | Max file size in bytes for real upload; 0 = unlimited |

### Request Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `source` | `"123"` / `"quark"` / `"tianyi"` | — | Source cloud provider |
| `share_url` | string | — | Share link URL |
| `access_code` | string | `""` | Share extraction code |
| `target_dir_id` | string | `"0"` | 115 target directory ID |
| `compute_hash` | `"auto"` / `"download"` / `"none"` | `"auto"` | Hash computation strategy |
| `dry_run` | bool | `false` | Preview mode, no actual upload |
| `include_folders` | bool | `false` | Include folders in transfer |
| `max_files` | int | `0` | Limit number of files (0 = all) |

## 📡 API

### `GET /health`

Health check endpoint. Returns `{"status": "ok"}`.

### `POST /transfer`

Transfer files from a share link to 115 cloud.

**Authentication:** If `API_KEY` is set, include `X-API-Key` header.

**Response:**

```json
{
  "source": "tianyi",
  "total": 5,
  "succeeded": 4,
  "failed": 1,
  "items": [
    {
      "name": "movie.mkv",
      "size": 1073741824,
      "status": "ok",
      "message": "Fast upload reuse succeeded",
      "sha1": "a1b2c3...",
      "head_sha1": "d4e5f6...",
      "md5": null,
      "file_id": "12345"
    }
  ]
}
```

**Status values:** `ok` (fast or real upload succeeded), `failed`, `dry_run`.

## 🏗️ Architecture

```text
POST /transfer
  → list files from source (123/Quark/Tianyi)
  → for each file:
      1. resolve SHA1 (from source or download to compute)
      2. try fast upload (SHA1 reuse check via p115client)
      3. if fast upload fails → download from source → real upload to 115
  → return per-file results
```

### Project Structure

```text
app/
├── main.py              # FastAPI routes
├── models.py            # Pydantic request/response models
├── clients/
│   ├── p115.py          # 115 fast upload + real upload
│   ├── pan123.py        # 123 Pan share API client
│   ├── quark.py         # Quark share API client
│   └── tianyi.py        # Tianyi share API client
├── core/
│   ├── hash.py          # SHA1 + HeadSHA1 computation
│   ├── http.py          # httpx client factory
│   ├── settings.py      # Pydantic settings (env vars)
│   └── types.py         # ShareFile dataclass + hash picker
└── services/
    └── transfer.py      # Transfer orchestration
```

## 📚 Documentation

| Topic | Description |
|-------|-------------|
| [Configuration](#-configuration) | Environment variables and request parameters |
| [API Reference](#-api) | Endpoint details for `/health` and `/transfer` |
| [Architecture](#%EF%B8%8F-architecture) | Data flow and project structure |

## 💬 FAQ

<details>
<summary>Is my 115 cookie safe?</summary>

Your cookie is only stored locally in `.env` and sent directly to 115's servers. This service does not transmit your cookie to any third party. However, treat your `.env` file like a password — do not commit it to version control.

</details>

<details>
<summary>What is "fast upload" (秒传)?</summary>

Fast upload checks if 115 already has a file with the same SHA1 hash. If so, 115 creates the file reference instantly without downloading or uploading any data. This is why the first transfer of a large file can complete in milliseconds.

</details>

<details>
<summary>Which share links are supported?</summary>

- **123 Pan**: `https://www.123pan.com/s/...`
- **Quark**: `https://pan.quark.cn/s/...`
- **Tianyi**: `https://cloud.189.cn/web/share?code=...`

Public shares work without cookies. Private shares may require the corresponding source cookie (`PAN123_COOKIE`, `QUARK_COOKIE`, `TIANYI_COOKIE`).

</details>

<details>
<summary>What happens if fast upload fails?</summary>

The service automatically falls back to real upload: it downloads the file from the source cloud, then uploads it to 115. You can control this with the `compute_hash` parameter — set it to `"download"` to always compute SHA1 from the downloaded file.

</details>

<details>
<summary>How do I deploy with Docker?</summary>

```bash
docker build -t pan-share-to-115 .
docker run -p 8000:8000 -e P115_COOKIE="UID=xxx; CID=xxx; SEID=xxx" pan-share-to-115
```

For persistent config, mount your `.env` file:

```bash
docker run -p 8000:8000 --env-file .env pan-share-to-115
```

</details>

---

## 🤝 Contributing

Contributions are welcome! Please follow these steps:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Development Setup

```bash
git clone https://github.com/zaynzhu/pan-share-to-115.git
cd pan-share-to-115
pip install -r requirements.txt
```

## ⭐ Star History

<a href="https://star-history.com/#zaynzhu/pan-share-to-115&Date">
 <picture>
   <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=zaynzhu/pan-share-to-115&type=Date&theme=dark" />
   <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/svg?repos=zaynzhu/pan-share-to-115&type=Date" />
   <img alt="Star History Chart" src="https://api.star-history.com/svg?repos=zaynzhu/pan-share-to-115&type=Date" />
 </picture>
</a>

## 🙏 Contributors

<a href="https://github.com/zaynzhu/pan-share-to-115/graphs/contributors">
  <img src="https://contrib.rocks/image?repo=zaynzhu/pan-share-to-115" />
</a>

---

## 📄 License

This project is licensed under the [MIT License](LICENSE).
