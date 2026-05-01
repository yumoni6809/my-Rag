# Obsidian RAG Service

从 GitHub 仓库拉取 Obsidian Markdown 笔记，自动解析、分块、向量化并存入 Qdrant 向量数据库，对外提供 HTTP API 供其他系统调用。

---

## 目录

- [环境要求](#环境要求)
- [快速开始](#快速开始)
- [配置说明](#配置说明)
- [API 接口文档](#api-接口文档)
- [项目结构](#项目结构)
- [模块说明](#模块说明)
- [自动更新方案](#自动更新方案)
- [常见问题](#常见问题)

---

## 环境要求

| 依赖 | 版本要求 |
|------|---------|
| Docker | 20.10+ |
| Docker Compose | v2.0+ |
| 磁盘空间 | 至少 2GB（含 embedding 模型下载） |
| 内存 | 建议 4GB+ |

---

## 快速开始

### 1. 克隆本项目

```bash
git clone <your-repo-url>
cd "My rag"
```

### 2. 配置环境变量

编辑 `.env` 文件，填入你的 GitHub 仓库地址：

```env
GITHUB_REPO_URL=https://github.com/yourname/your-obsidian-repo.git
GITHUB_BRANCH=main
GITHUB_TOKEN=ghp_xxxxxxxxxxxx
```

> **说明**：
> - 公开仓库可不填 `GITHUB_TOKEN`
> - 私有仓库必须填 `GITHUB_TOKEN`（需要 `repo` 权限）

### 3. 启动服务

```bash
docker compose up -d --build
```

首次启动会：
- 拉取 Qdrant 镜像并启动向量数据库
- 构建 FastAPI 服务镜像（含 `sentence-transformers` 模型下载，约需几分钟）
- 启动 API 服务，监听 `http://localhost:8000`

### 4. 验证服务运行

```bash
curl http://localhost:8000/health
```

预期返回：

```json
{"status": "ok"}
```

### 5. 首次入库（从 GitHub 同步笔记）

```bash
curl -X POST http://localhost:8000/ingest \
  -H "X-API-Key: change-me"
```

预期返回：

```json
{
  "status": "ok",
  "git": {
    "status": "cloned",
    "commit": "a1b2c3d4e5f6"
  },
  "files_total": 42,
  "chunks_total": 186
}
```

### 6. 检索笔记

```bash
curl -X POST http://localhost:8000/search \
  -H "Content-Type: application/json" \
  -H "X-API-Key: change-me" \
  -d "{\"query\":\"RAG怎么搭建？\",\"top_k\":5}"
```

预期返回：

```json
{
  "query": "RAG怎么搭建？",
  "results": [
    {
      "text": "RAG 搭建记录...",
      "score": 0.83,
      "metadata": {
        "source_path": "技术笔记/RAG.md",
        "title": "RAG搭建记录",
        "tags": ["RAG", "AI"],
        "heading": "向量数据库选型",
        "type": "tech"
      }
    }
  ]
}
```

---

## 配置说明

所有配置通过 `.env` 文件管理：

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| `GITHUB_REPO_URL` | GitHub 仓库地址 | - |
| `GITHUB_BRANCH` | 分支名 | `main` |
| `GITHUB_TOKEN` | GitHub 访问令牌（私有仓库必填） | 空 |
| `LOCAL_REPO_PATH` | 容器内仓库克隆路径 | `/data/repo` |
| `QDRANT_URL` | Qdrant 服务地址 | `http://qdrant:6333` |
| `QDRANT_COLLECTION` | Qdrant collection 名称 | `obsidian_notes` |
| `EMBEDDING_MODEL` | Embedding 模型名称 | `BAAI/bge-small-zh-v1.5` |
| `API_KEY` | API 鉴权密钥 | `change-me` |
| `CHUNK_SIZE` | 分块大小（字符数） | `800` |
| `CHUNK_OVERLAP` | 分块重叠大小（字符数） | `120` |
| `SYNC_INCLUDE_DIRS` | 只同步的目录（逗号分隔，空表示全部） | `博客,技术笔记,项目记录` |
| `SYNC_EXCLUDE_DIRS` | 排除的目录（逗号分隔） | `.git,.obsidian,.trash,仓库/截图` |
| `SYNC_EXCLUDE_EXTS` | 排除的文件扩展名（逗号分隔） | `.png,.jpg,.jpeg,.gif,.webp,.mp4,.zip,.pdf` |

### 配置示例

**场景一：同步所有目录**

```env
SYNC_INCLUDE_DIRS=
```

留空表示不限制目录，所有 `.md` 文件都会被同步（排除目录除外）。

**场景二：只同步特定目录**

```env
SYNC_INCLUDE_DIRS=博客,技术笔记
```

只有 `博客/` 和 `技术笔记/` 目录下的 `.md` 文件会被处理。

**场景三：额外排除某些目录**

```env
SYNC_EXCLUDE_DIRS=.git,.obsidian,.trash,仓库/截图,草稿
```

在默认排除的基础上，额外排除 `草稿/` 目录。

---

## API 接口文档

### 1. 健康检查

```
GET /health
```

**无需鉴权**

**响应：**

```json
{
  "status": "ok"
}
```

---

### 2. 同步入库

```
POST /ingest
Header: X-API-Key: <your-api-key>
```

**流程：**

1. 从 GitHub clone 或 pull 最新代码
2. 扫描所有符合条件的 `.md` 文件
3. 解析 frontmatter、wiki 链接、标签
4. 按标题结构分块（约 800 字/块，重叠 120 字）
5. 使用 `bge-small-zh-v1.5` 模型生成向量
6. 删除旧数据，写入新向量到 Qdrant

**响应：**

```json
{
  "status": "ok",
  "git": {
    "status": "cloned | pulled | unchanged",
    "commit": "a1b2c3d4e5f6"
  },
  "files_total": 42,
  "chunks_total": 186
}
```

**响应字段说明：**

| 字段 | 说明 |
|------|------|
| `git.status` | `cloned` 首次克隆 / `pulled` 有更新 / `unchanged` 无变化 |
| `git.commit` | 当前 commit hash（前 12 位） |
| `files_total` | 处理的 .md 文件总数 |
| `chunks_total` | 生成的向量 chunk 总数 |

---

### 3. 检索笔记

```
POST /search
Header: X-API-Key: <your-api-key>
Content-Type: application/json
```

**请求体：**

```json
{
  "query": "我之前关于RAG的笔记有哪些？",
  "top_k": 5,
  "filters": {
    "tags": ["RAG"],
    "type": "tech"
  }
}
```

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `query` | string | 是 | 检索问题 |
| `top_k` | int | 否 | 返回结果数量，默认 5 |
| `filters` | object | 否 | metadata 过滤条件，支持 `tags`、`type`、`source_path`、`title`、`heading` |

**响应：**

```json
{
  "query": "我之前关于RAG的笔记有哪些？",
  "results": [
    {
      "text": "相关片段内容...",
      "score": 0.83,
      "metadata": {
        "source_path": "技术笔记/RAG.md",
        "title": "RAG搭建记录",
        "tags": ["RAG", "AI"],
        "heading": "向量数据库选型",
        "type": "tech"
      }
    }
  ]
}
```

**使用示例：**

```bash
# 基础检索
curl -X POST http://localhost:8000/search \
  -H "Content-Type: application/json" \
  -H "X-API-Key: change-me" \
  -d "{\"query\":\"机器学习入门\",\"top_k\":3}"

# 带标签过滤
curl -X POST http://localhost:8000/search \
  -H "Content-Type: application/json" \
  -H "X-API-Key: change-me" \
  -d "{\"query\":\"深度学习\",\"top_k\":5,\"filters\":{\"tags\":[\"AI\"]}}"

# 按文档类型过滤
curl -X POST http://localhost:8000/search \
  -H "Content-Type: application/json" \
  -H "X-API-Key: change-me" \
  -d "{\"query\":\"项目进度\",\"filters\":{\"type\":\"project\"}}"
```

---

### 4. 查看统计信息

```
GET /stats
Header: X-API-Key: <your-api-key>
```

**响应：**

```json
{
  "collection": "obsidian_notes",
  "points_count": 860
}
```

---

## 项目结构

```
My rag/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI 入口，定义 4 个 API 路由
│   ├── config.py            # 从 .env 读取所有配置
│   ├── git_sync.py          # GitHub clone/pull 逻辑
│   ├── loader.py            # 扫描 .md 文件，按 include/exclude 过滤
│   ├── parser.py            # 解析 frontmatter、wiki链接、标签、图片
│   ├── chunker.py           # 按 Markdown 标题分块 + 滑动窗口
│   ├── embedder.py          # sentence-transformers 本地 embedding
│   ├── vector_store.py      # Qdrant collection 管理、upsert、检索
│   ├── schemas.py           # Pydantic 请求/响应模型
│   └── utils.py             # chunk_id SHA256 哈希工具
├── data/
│   └── repo/                # GitHub 仓库克隆到此目录
├── .env                     # 环境变量配置
├── requirements.txt         # Python 依赖
├── Dockerfile               # Python 3.11-slim + git
├── docker-compose.yml       # FastAPI + Qdrant 双服务编排
└── README.md
```

---

## 模块说明

### Git 同步模块 (git_sync.py)

- 自动判断：目录不存在则 `clone`，已存在则 `pull`
- 支持通过 `GITHUB_TOKEN` 拉取私有仓库
- 支持指定分支
- 返回 `{status, commit}` 结构

### Markdown 扫描模块 (loader.py)

- 只扫描 `.md` 文件
- 按 `SYNC_EXCLUDE_DIRS` 排除目录（递归生效）
- 按 `SYNC_EXCLUDE_EXTS` 排除附件文件
- 若配置了 `SYNC_INCLUDE_DIRS`，只扫描指定目录

### Markdown 解析模块 (parser.py)

解析顺序：

1. 提取 YAML frontmatter（tags、type、title 等）
2. 提取内联标签 `#AI` `#RAG`
3. 清洗 Obsidian wiki 链接 `[[xxx]]` → `xxx`
4. 删除图片链接 `![[xxx.png]]` 和 `![alt](path)`
5. 去除 Markdown 格式化，保留纯文本

**title 优先级：** frontmatter.title > 一级标题 > 文件名

### 分块模块 (chunker.py)

- 优先按 Markdown 标题（h1-h6）拆分为 section
- 每个 section 按 `CHUNK_SIZE`（默认 800 字）滑动窗口切块
- 相邻块之间有 `CHUNK_OVERLAP`（默认 120 字）重叠
- 每个 chunk 保留 metadata：source_path、title、heading、tags、type、chunk_index
- chunk_id 由 `sha256(source_path + chunk_index + text)` 生成

### Embedding 模块 (embedder.py)

- 默认模型：`BAAI/bge-small-zh-v1.5`（中文优化，512 维）
- 模型首次加载时自动下载，后续缓存在 Docker 镜像中
- 输出归一化向量

### Qdrant 向量库模块 (vector_store.py)

- 自动创建 collection（如不存在）
- 支持按 `source_path` 删除旧 chunk（增量更新的关键）
- 支持 metadata 过滤检索
- 使用余弦相似度

---

## 自动更新方案

### 方案一：Cron 定时同步（推荐初始使用）

在服务器上配置定时任务，每小时自动同步：

```bash
crontab -e
```

添加：

```
0 * * * * curl -X POST http://127.0.0.1:8000/ingest -H "X-API-Key: change-me"
```

### 方案二：GitHub Webhook（后续扩展）

```
GitHub push
    ↓
Webhook 访问 /webhook/github
    ↓
验证 secret
    ↓
触发 ingest
```

> Webhook 接口暂未实现，属于 P3 优先级。

---

## 常见问题

### Q: 首次启动很慢？

首次启动时 `sentence-transformers` 需要下载 `bge-small-zh-v1.5` 模型（约 100MB），下载完成后会缓存在 Docker 镜像中，后续启动不再需要下载。

### Q: 如何更换 Embedding 模型？

修改 `.env` 中的 `EMBEDDING_MODEL`，支持 HuggingFace 上的任何 sentence-transformers 模型：

```env
EMBEDDING_MODEL=shibing624/text2vec-base-chinese
```

> 注意：更换模型后需要重新执行 `/ingest` 重建所有向量。

### Q: 如何查看 Qdrant 中的数据？

访问 Qdrant Web UI：

```
http://localhost:6333/dashboard
```

### Q: 如何只同步特定目录的笔记？

修改 `.env`：

```env
SYNC_INCLUDE_DIRS=技术笔记,博客
```

多个目录用逗号分隔。留空则同步所有目录。

### Q: 增量更新是怎么工作的？

每次执行 `/ingest` 时：

1. `git pull` 拉取最新代码
2. 扫描所有 `.md` 文件
3. 对每个文件，先删除该 `source_path` 下的旧 chunk
4. 重新解析、分块、向量化并写入

这意味着即使只修改了一个文件，该文件的向量会被完整重建。

### Q: 如何对接 Dify / VCP / AstrBot？

本服务提供标准 HTTP JSON API，任何支持 HTTP 调用的系统都可以对接。

**Dify 对接方式：** 在 Dify 工作流中添加 HTTP 请求节点，调用 `/search` 接口。

**VCP 对接方式：** 注册为 VCP tool，调用 `/search` 接口。

**AstrBot 对接方式：** 在插件中通过 HTTP 调用 `/search` 接口获取上下文。

---

## 停止与清理

```bash
# 停止服务
docker compose down

# 停止并删除数据（包括 Qdrant 数据）
docker compose down -v

# 重建镜像
docker compose up -d --build
```
