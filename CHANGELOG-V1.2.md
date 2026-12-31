# V1.2 修复记录（可部署版）

## 部署可用性

1. `backend/Dockerfile` 改为 shell 启动命令 `uvicorn ... --port ${PORT:-8000}`，修复 Render 注入端口时容器仍监听 8000 导致健康检查失败的问题；本地/Docker Compose 仍默认 8000。
2. `backend/app.py` 启动时自动执行幂等 `backend/schema.sql`，Neon 等托管 PostgreSQL 无需手动建表；`CREATE EXTENSION` 单独用自动提交连接执行，失败只记录日志、不阻断建表。
3. `db/schema.sql` 复制到 `backend/schema.sql`，因为 Render Blueprint 的构建上下文是 `backend/`。
4. `render.yaml`：静态站点构建命令改为 `npm ci && npm run build`；后端增加 `healthCheckPath: /health`。
   - API 服务与数据库固定在 `region: ohio`（俄亥俄）；Render 静态站点不支持 `region` 字段，保持默认。
5. 新增 `.gitignore`，排除 `node_modules/`、`dist/`、`.env`、缓存、`*.zip` 等，避免仓库再次混入依赖与无关文件。
6. `CORS_ORIGINS` 解析时去除空格和末尾 `/`；`/health` 在数据库不可用时返回 503 与错误详情，正常时返回 `status/database/leads/version`。
7. 新增 `DEMO_SEED` 开关（默认开启）：设为 `0` 时，客户表为空也不再插入演示客户。
8. 修复仓库目录结构：GitHub 上恢复为根目录下 `backend/`、`frontend/`、`db/`、`tests/`，`README.md` 恢复为项目说明（此前被 `.pytest_cache/README.md` 覆盖），`render.yaml` 的 `rootDir` 重新有效。
9. `render.yaml` 增加 Render 免费 PostgreSQL（`zhuguang-db`，1 GB，30 天到期），后端 `DATABASE_URL` 由 `fromDatabase` 自动注入；同时预设默认域名对应的 `CORS_ORIGINS` / `VITE_API_BASE`，实现 Blueprint 一键部署。文档补充了 30 天到期说明与切换到 Neon 的步骤。

## 前端构建修复

1. `frontend/package.json` 补充 `@types/react`、`@types/react-dom` 开发依赖，并提交 `package-lock.json`，支持 `npm ci` 与 Render 构建。
2. 新增 `frontend/src/vite-env.d.ts`，使 `import.meta.env.VITE_API_BASE` 有类型定义。
3. 修复 `App.tsx` 中导航数组与查找回调的隐式 any/类型错误；调整后端不可用时的提示文案，避免线上部署时提示去启动 Docker。

## 文档与测试

1. 更新 `README.md`：明确已实现/未实现范围（真实 AI 执行仍未接入）、本地启动方式、API 一览。
2. 重写 `DEPLOY-FREE.md`：补充 Neon pooled 连接串、Render 环境变量对照、验证步骤与常见问题排查。
3. 扩展 `tests/test_source_regressions.py`：覆盖自动建表、动态端口、Render 配置、CORS 处理与前端构建依赖。

## 验证边界

- 已通过：`npm run build`（Vite 生产构建）、`python -m py_compile backend/app.py`、`python -m unittest discover tests`。
- 未完成：本机无 Docker / PostgreSQL，容器镜像构建、真实 Neon 连接与 Render 线上端到端验证需在部署后完成。
