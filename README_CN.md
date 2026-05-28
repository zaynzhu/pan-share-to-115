<div align="center">

# 📤 Pan Share to 115

从 123/夸克/天翼网盘分享链接转存文件到 115，支持秒传和真实上传。

[English](README.md)

</div>

<div align="center">

![License](https://img.shields.io/github/license/zaynzhu/pan-share-to-115?style=for-the-badge)
![Stars](https://img.shields.io/github/stars/zaynzhu/pan-share-to-115?style=for-the-badge)
![Last Commit](https://img.shields.io/github/last-commit/zaynzhu/pan-share-to-115?style=for-the-badge)
![Issues](https://img.shields.io/github/issues/zaynzhu/pan-share-to-115?style=for-the-badge)

</div>

---

> [!TIP]
> 一个 FastAPI 服务，接收 123 盘、夸克、天翼网盘的分享链接，解析文件 hash，
> 转存到 115 网盘。支持秒传（115 已有该文件时瞬间完成），
> 秒传失败自动降级为真实下载上传。

## ✨ Features

- **三个源** — 支持 123 盘、夸克、天翼网盘分享链接
- **秒传** — 基于 SHA1 的瞬时转存，115 已有文件时秒完成
- **真实上传兜底** — 秒传失败时自动从源端下载并上传到 115
- **Hash 解析** — 优先用源端提供的 SHA1，否则流式下载计算
- **API Key 认证** — 可选 `X-API-Key` header 认证
- **Docker 部署** — 单容器部署，环境变量配置
- **Dry Run 模式** — 预览转存结果，不实际上传

## 🚀 Quick Start

### Step 1: 获取 115 cookie

浏览器登录 [115.com](https://115.com)，打开 DevTools (F12) → Application → Cookies，复制完整的 cookie 字符串（必须包含 `UID=`、`CID=`、`SEID=`）。

### Step 2: 配置

```bash
git clone https://github.com/zaynzhu/pan-share-to-115.git
cd pan-share-to-115
cp .env.example .env
```

编辑 `.env`，填入你的 115 cookie：

```
P115_COOKIE=UID=xxx; CID=xxx; SEID=xxx
```

### Step 3: 安装并运行

```bash
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### Step 4: 用 dry run 测试

建议先用 `dry_run: true` 测试——只列出文件，不实际上传：

```bash
curl -X POST http://localhost:8000/transfer \
  -H "Content-Type: application/json" \
  -d '{
    "source": "tianyi",
    "share_url": "https://cloud.189.cn/web/share?code=xxxx",
    "dry_run": true
  }'
```

确认文件列表无误后，将 `dry_run` 设为 `false` 即可开始转存。

### Step 5: 设置 API key（推荐）

在 `.env` 中添加：

```
API_KEY=my-secret-123
```

之后请求时带上 header：

```bash
curl -X POST http://localhost:8000/transfer \
  -H "Content-Type: application/json" \
  -H "X-API-Key: my-secret-123" \
  -d '{"source": "tianyi", "share_url": "..."}'
```

## 📦 Installation

### 源码安装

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
- 115 网盘账号（需要 cookie）

## 💡 Usage

### 从天翼网盘转存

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

### 从夸克转存

```bash
curl -X POST http://localhost:8000/transfer \
  -H "Content-Type: application/json" \
  -d '{
    "source": "quark",
    "share_url": "https://pan.quark.cn/s/abc123",
    "access_code": "提取码"
  }'
```

### Dry Run（仅预览）

设置 `dry_run: true` 可以预览哪些文件会被转存，不会实际上传：

```json
{
  "source": "123",
  "share_url": "https://www.123pan.com/s/abc123",
  "dry_run": true
}
```

## 🔧 Configuration

### 环境变量

| 变量 | 必填 | 说明 |
|------|------|------|
| `P115_COOKIE` | 是 | 115 网盘 cookie |
| `PAN123_COOKIE` | 否 | 123 盘 cookie |
| `QUARK_COOKIE` | 否 | 夸克 cookie |
| `TIANYI_COOKIE` | 否 | 天翼 cookie |
| `BROWSER_ID` | 否 | 天翼 `browser-id` header |
| `USER_AGENT` | 否 | 自定义 User-Agent |
| `DOWNLOAD_TIMEOUT` | 否 | 下载超时秒数（默认 300） |
| `API_KEY` | 否 | 设置后 `/transfer` 需带 `X-API-Key` header |
| `UPLOAD_DELAY` | 否 | 真实上传间隔秒数，用于限速（默认 5.0） |
| `MAX_FILE_SIZE` | 否 | 真实上传最大文件大小（字节），0 = 不限制 |

### 请求参数

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `source` | `"123"` / `"quark"` / `"tianyi"` | — | 源网盘 |
| `share_url` | string | — | 分享链接 |
| `access_code` | string | `""` | 提取码 |
| `target_dir_id` | string | `"0"` | 115 目标目录 ID |
| `compute_hash` | `"auto"` / `"download"` / `"none"` | `"auto"` | Hash 计算策略 |
| `dry_run` | bool | `false` | 仅预览，不上传 |
| `include_folders` | bool | `false` | 包含文件夹 |
| `max_files` | int | `0` | 限制文件数（0 = 全部） |

## 📡 API

### `GET /health`

健康检查端点，返回 `{"status": "ok"}`。

### `POST /transfer`

转存分享链接中的文件到 115 网盘。

**认证**：如果设置了 `API_KEY`，需要带 `X-API-Key` header。

**响应示例：**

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

**状态值**：`ok`（秒传或真实上传成功）、`failed`（失败）、`dry_run`（预览）。

## 🏗️ Architecture

```text
POST /transfer
  → 从源端列出文件（123/夸克/天翼）
  → 逐个文件：
      1. 解析 SHA1（源端提供或下载计算）
      2. 尝试秒传（p115client SHA1 复用检测）
      3. 秒传失败 → 从源端下载 → 真实上传到 115
  → 返回每个文件的结果
```

### 项目结构

```text
app/
├── main.py              # FastAPI 路由
├── models.py            # Pydantic 请求/响应模型
├── clients/
│   ├── p115.py          # 115 秒传 + 真实上传
│   ├── pan123.py        # 123 盘分享 API 客户端
│   ├── quark.py         # 夸克分享 API 客户端
│   └── tianyi.py        # 天翼分享 API 客户端
├── core/
│   ├── hash.py          # SHA1 + HeadSHA1 计算
│   ├── http.py          # httpx 客户端工厂
│   ├── settings.py      # Pydantic 配置（环境变量）
│   └── types.py         # ShareFile 数据类 + hash 提取
└── services/
    └── transfer.py      # 转存编排
```

## 📚 Documentation

| 主题 | 说明 |
|------|------|
| [配置](#-configuration) | 环境变量和请求参数 |
| [API 参考](#-api) | `/health` 和 `/transfer` 端点详情 |
| [架构](#%EF%B8%8F-architecture) | 数据流和项目结构 |

## 💬 FAQ

<details>
<summary>我的 115 cookie 安全吗？</summary>

你的 cookie 仅存储在本地 `.env` 文件中，直接发送到 115 服务器。本服务不会将你的 cookie 传输给任何第三方。但请像保护密码一样对待 `.env` 文件——不要提交到版本控制。

</details>

<details>
<summary>什么是"秒传"？</summary>

秒传通过 SHA1 哈希检查 115 是否已有相同文件。如果已有，115 会瞬间创建文件引用，无需下载或上传任何数据。这就是为什么大文件的首次转存可以在毫秒内完成。

</details>

<details>
<summary>支持哪些分享链接？</summary>

- **123 盘**：`https://www.123pan.com/s/...`
- **夸克**：`https://pan.quark.cn/s/...`
- **天翼**：`https://cloud.189.cn/web/share?code=...`

公开分享链接不需要 cookie。私有分享可能需要对应的源网盘 cookie（`PAN123_COOKIE`、`QUARK_COOKIE`、`TIANYI_COOKIE`）。

</details>

<details>
<summary>秒传失败会怎样？</summary>

服务会自动降级为真实上传：从源网盘下载文件，然后上传到 115。可以通过 `compute_hash` 参数控制——设为 `"download"` 则始终从下载的文件计算 SHA1。

</details>

<details>
<summary>如何用 Docker 部署？</summary>

```bash
docker build -t pan-share-to-115 .
docker run -p 8000:8000 -e P115_COOKIE="UID=xxx; CID=xxx; SEID=xxx" pan-share-to-115
```

持久化配置可挂载 `.env` 文件：

```bash
docker run -p 8000:8000 --env-file .env pan-share-to-115
```

</details>

---

## 🤝 Contributing

欢迎贡献！请遵循以下步骤：

1. Fork 仓库
2. 创建功能分支 (`git checkout -b feature/amazing-feature`)
3. 提交更改 (`git commit -m 'Add amazing feature'`)
4. 推送分支 (`git push origin feature/amazing-feature`)
5. 发起 Pull Request

### 开发环境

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

本项目基于 [MIT License](LICENSE) 开源。
