# 追光 V1.2 免费部署说明

## 服务组成
- Render Static Site：React/Vite 前端
- Render Web Service：FastAPI 后端（免费实例会休眠）
- Neon：托管 PostgreSQL（免费额度，需自行创建数据库）

## 部署步骤
1. 将项目推送到 GitHub 仓库默认分支。
2. 在 Neon 创建 PostgreSQL 项目，复制 pooled connection string，确保连接串包含 `sslmode=require`。
3. 在 Render 选择 New > Blueprint，连接 GitHub 仓库并使用根目录 `render.yaml`。
4. 为 `zhuguang-api` 设置 `DATABASE_URL` 为 Neon 连接串；`CORS_ORIGINS` 填前端 Render 域名（例如 `https://zhuguang-web.onrender.com`）。
5. 为 `zhuguang-web` 设置 `VITE_API_BASE` 为后端 Render 域名（例如 `https://zhuguang-api.onrender.com`）。
6. 重新部署前端，并访问后端 `/health` 检查数据库连通性。

## 重要限制
- Render 免费 Web Service 会在空闲后休眠，唤醒有延迟。
- Neon 免费套餐有计算额度及存储限制。
- 当前项目没有登录认证和细粒度权限，不应存放真实客户隐私或商业机密。
- 首次部署前需要执行 `db/schema.sql` 初始化数据库；当前 Render Blueprint 不自动初始化 Neon schema。
- Agent 目前是任务与审批工作流，不代表已接入真实模型执行。
