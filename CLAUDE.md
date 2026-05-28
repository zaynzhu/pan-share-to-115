# Pan Share to 115 — 项目规则

## 项目概览

FastAPI 服务，将 123 盘/夸克/天翼网盘分享链接的文件转存到 115 网盘。支持秒传 + 真实上传兜底。

## 命令速查

```bash
# 安装依赖（推荐清华镜像）
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

# 运行服务
uvicorn app.main:app --host 127.0.0.1 --port 8000

# Docker
docker build -t pan-share-to-115 .
docker run -p 8000:8000 --env-file .env pan-share-to-115
```

## 环境变量

| 变量 | 必填 | 说明 |
|------|------|------|
| `P115_COOKIE` | ✅ | 115 网盘 cookie（必须含 UID、CID、SEID） |
| `PAN123_COOKIE` | ❌ | 123 盘 cookie（公开分享不需要） |
| `QUARK_COOKIE` | ❌ | 夸克 cookie |
| `TIANYI_COOKIE` | ❌ | 天翼 cookie |
| `BROWSER_ID` | ❌ | 天翼 browser-id header |
| `API_KEY` | ❌ | 设置后 `/transfer` 需带 `X-API-Key` header |
| `UPLOAD_DELAY` | ❌ | 真实上传间隔秒数（默认 5.0） |
| `MAX_FILE_SIZE` | ❌ | 真实上传最大文件字节数，0=不限 |
| `DOWNLOAD_TIMEOUT` | ❌ | 下载超时秒数（默认 300） |

## p115client 关键用法

使用 `p115client` 库与 115 交互。**必须按以下方式调用，不要猜测其他 API：**

```python
from p115client import P115Client

client = P115Client(cookie)

# 秒传检查
result = client.upload_init({
    "filesha1": sha1,
    "filesize": size,
    "filename": name,
    "target": "U_1_" + parent_id,
    "fileid": sha1,
})

# 真实上传（必须用 HTTPS endpoint）
resp = client.upload_file(
    file=file_data,
    pid=parent_id,
    filename=name,
    filesha1=sha1,
    filesize=size,
    endpoint="https://oss-cn-shenzhen.aliyuncs.com",
)
```

- `upload_init` 返回 `{"status": 2}` 表示秒传成功
- `upload_file` 的 `endpoint` 默认是 HTTP，**必须显式传 HTTPS URL**

## 架构要点

- **秒传优先**：先 `upload_init` 检查 SHA1 复用，失败才走真实上传
- **123 盘 lazy URL**：`list_files` 不调 `get_download_info`，仅在需要时通过 `resolve_download_url` 获取
- **限速**：真实上传之间有 `upload_delay` 秒间隔，防止触发风控
- **文件大小限制**：`max_file_size > 0` 时超过阈值的文件会跳过真实上传

## 红线

- **不要**移除 rate limiting（`upload_delay`）
- **不要**在 `upload_file` 中使用 HTTP endpoint
- **不要**在 `list_files` 阶段批量获取下载 URL（123 盘性能陷阱）
- **不要**提交 `.env` 文件
