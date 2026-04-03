# 日报及周报管理系统

基于 Vue 3 + FastAPI 的团队日报、周报、月报管理平台，支持工作分析、排名统计、组织架构管理等功能。

## 功能特性

- **日报管理** — 提交日报、查看团队日报、日报详情与附件
- **周报管理** — 周报填写、团队周报列表、周报详情
- **月报管理** — 月报撰写、月报汇总查看
- **工作分析** — 个人画像、团队分析、任务看板、任务详情
- **排名统计** — 多维度统计排名、数据图表可视化（ECharts）
- **系统管理** — 用户管理、组织架构管理、标签管理、系统配置
- **消息通知** — 站内通知、钉钉集成
- **文件上传** — 本地存储 / 阿里云 OSS 双模式
- **导出功能** — 报告导出

## 技术栈

| 层级 | 技术 |
| --- | --- |
| 前端 | Vue 3 + Vue Router + Pinia + Element Plus + ECharts |
| 后端 | FastAPI + SQLAlchemy (async) + Pydantic |
| 数据库 | MySQL 8.0 |
| 缓存/队列 | Redis 7 + Celery |
| 富文本编辑 | wangEditor 5 |
| 反向代理 | Nginx |
| 容器化 | Docker Compose |

## 快速开始

### 方式一：Docker 部署（推荐）

1. 复制并编辑环境配置：

```bash
cp .env.example .env
# 编辑 .env，修改数据库密码、SECRET_KEY 等
```

2. 启动所有服务：

```bash
docker compose up -d
```

3. 访问 `http://localhost`，使用默认管理员账号登录。

### 方式二：本地开发

**后端：**

```bash
cd backend
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux/macOS
source .venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

**前端：**

```bash
cd frontend
npm install
npm run dev
```

**依赖服务：**

确保本地运行了 MySQL 8.0 和 Redis，或使用 Docker 单独启动：

```bash
docker compose up mysql redis -d
```

## 项目结构

```
.
├── backend/                 # FastAPI 后端
│   ├── app/
│   │   ├── api/             # 路由接口
│   │   ├── core/            # 配置、安全、数据库、依赖
│   │   ├── models/          # SQLAlchemy 数据模型
│   │   ├── schemas/         # Pydantic 请求/响应模型
│   │   ├── services/        # 业务逻辑
│   │   ├── tasks/           # Celery 异步任务
│   │   └── main.py          # 应用入口
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/                # Vue 3 前端
│   ├── src/
│   │   ├── api/             # Axios 请求封装
│   │   ├── components/      # 通用组件
│   │   ├── layouts/         # 布局组件
│   │   ├── router/          # 路由配置
│   │   ├── stores/          # Pinia 状态管理
│   │   ├── styles/          # 全局样式
│   │   └── views/           # 页面视图
│   ├── package.json
│   └── Dockerfile
├── docker-compose.yml       # 容器编排
├── nginx.conf               # Nginx 配置
├── .env                     # 环境变量（不入库）
└── README.md
```

## 注意事项

- **SECRET_KEY**：生产环境务必替换为随机生成的强密钥（至少 32 位）
- **ADMIN_PASSWORD**：首次部署后请立即修改默认管理员密码
- **CORS_ORIGINS**：生产环境应设置为实际前端域名，不要使用 `*`
- **数据库密码**：请在 `.env` 中设置强密码，不要使用默认值
- **.env 文件**：包含敏感信息，已在 `.gitignore` 中排除，不要提交到版本库
