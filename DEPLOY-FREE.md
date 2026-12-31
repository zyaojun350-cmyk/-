# 追光 V1.2 免费部署说明（Render + Neon）

> 适用版本：V1.2。仓库根目录需包含 `backend/`、`frontend/`、`db/`、`render.yaml`、`README.md`。
> 注意：仓库名称、子目录层级必须正确；不要只上传子目录里的散文件。

## 服务组成

| 服务 | 平台 | 说明 |
|---|---|---|
| `zhuguang-api` | Render Web Service（Docker，免费实例） | FastAPI 后端，读取平台注入的 `$PORT`，启动时自动建表 |
| `zhuguang-web` | Render Static Site（免费） | React/Vite 构建后的静态前端 |
| 数据库 | Neon PostgreSQL（免费套餐） | 托管 PostgreSQL，需自行创建项目并复制连接串 |

`render.yaml` 已把两个服务固定到 `ohio`（美国东部）区域，与当前 Neon 项目（AWS US East 2，俄亥俄）同区域；Render 服务的区域创建后不可修改，若改用其他 Neon 区域，请同步调整 `region`。

## 第 1 步：确认 GitHub 仓库结构

仓库默认分支根目录应为：

```
README.md
DEPLOY-FREE.md
CHANGELOG-V1.2.md
render.yaml
docker-compose.yml
.gitignore
backend/{Dockerfile, app.py, requirements.txt, schema.sql}
frontend/{package.json, package-lock.json, index.html, vite.config.ts, tsconfig.json, src/...}
db/schema.sql
tests/test_source_regressions.py
```

不应提交 `node_modules/`、`dist/`、`.pytest_cache/`、`.env`、`*.zip`（已在 `.gitignore` 中排除）。

## 第 2 步：Neon 创建数据库

1. 打开 <https://console.neon.tech/> 登录（可用 Google/GitHub 账号）。
2. 新建项目（New Project），区域建议选离用户/客户较近的，例如 `AWS Asia Southeast 1 (Singapore)`；PostgreSQL 版本用默认即可。
3. 在项目页点击 **Connect**，打开 **Connection pooling**（连接池）/选择 pooled 连接串。
4. 复制类似下面的连接串（**这是密码，不要发到公开仓库或聊天群**）：

   ```
   postgresql://neondb_owner:npg_xxxxxxxx@ep-xxxx-pooler.ap-southeast-1.aws.neon.tech/neondb?sslmode=require&channel_binding=require
   ```

5. 确认连接串里有 `sslmode=require`。如果后续后端连接报 `channel_binding` 相关错误，可去掉 `&channel_binding=require` 再试。

> 不需要手动执行 `db/schema.sql`：后端启动时会自动执行 `backend/schema.sql`（幂等）。

## 第 3 步：Render 一键 Blueprint

1. 打开 <https://dashboard.render.com/>，用 GitHub 账号登录并授权访问该仓库。
2. 点击 **New + → Blueprint**，选择仓库 `zyaojun350-cmyk/-`，Blueprint 文件保持默认 `render.yaml`。
3. Render 会列出两个服务，并按 `render.yaml` 要求填写 `sync: false` 的环境变量：

   | 服务 | 变量 | 填什么 |
   |---|---|---|
   | `zhuguang-api` | `DATABASE_URL` | 第 2 步 Neon 的 **pooled** 连接串 |
   | `zhuguang-api` | `CORS_ORIGINS` | 前端公网地址，如 `https://zhuguang-web.onrender.com` |
   | `zhuguang-web` | `VITE_API_BASE` | 后端公网地址，如 `https://zhuguang-api.onrender.com` |

   `CORS_ORIGINS` / `VITE_API_BASE` 必须填**公网 HTTPS 地址**，不要填 `localhost` 或 Render 内网地址。
   如果创建时还不确定最终地址，可先留空，等服务创建后到各服务的 **Environment** 页补填（前端修改 `VITE_API_BASE` 后需要手动 **Manual Deploy → Clear build cache & deploy** 让构建重新注入）。
4. 确认创建，等待两个服务部署完成（首次约 3–8 分钟）。服务实际域名以 Render 控制台显示为准；如果 `zhuguang-api` / `zhuguang-web` 子域名被占用而发生变化，请回到上表同步修改。

## 第 4 步：验证

1. 打开 `https://<后端域名>/health`，应返回类似：

   ```json
   {"status":"ok","database":"connected","leads":2,"version":"1.2.0"}
   ```

   若返回 `503`，看 `detail` 与 Render 后端日志（Logs）；常见原因是 `DATABASE_URL` 复制错误或 Neon 连接串缺少 `sslmode=require`。

2. 打开 `https://<前端域名>/`，工作台应显示客户总数 2（首次建表自动插入的演示客户）、阶段分布和最近客户。
3. 到「客户 CRM」新增一个客户并搜索；到「AI Agent 中心」创建一个任务，再到「审批中心」批准/拒绝，刷新后状态应保持。
4. 回到 `/health`，`leads` 数量应随新增客户变化，说明前后端与数据库已连通。

## 环境变量汇总

| 变量 | 必填 | 说明 |
|---|---|---|
| `DATABASE_URL` | 是 | Neon pooled 连接串（含 `sslmode=require`） |
| `CORS_ORIGINS` | 是 | 允许跨域的前端来源，多个用英文逗号分隔；后端会自动去掉空格和末尾 `/` |
| `VITE_API_BASE` | 是 | 前端构建时注入的后端公网地址，末尾不要带 `/` |
| `DEMO_SEED` | 否 | 默认 `1`：客户表为空时插入 2 条演示客户；设为 `0` 关闭 |

## 常见问题

| 现象 | 原因 / 处理 |
|---|---|
| 前端页面打开但提示「暂时无法连接后端」 | `VITE_API_BASE` 未填/填错，或后端休眠唤醒中。检查后端 `/health`，确认地址后重新部署前端 |
| 浏览器控制台 CORS 报错 | `CORS_ORIGINS` 与前端实际访问域名不一致（含 `https://`、无末尾 `/`）。修改后 Render 会自动重启后端 |
| `/health` 返回 503 | 数据库连接失败：核对 Neon 连接串、密码、`sslmode`；查看后端 Logs |
| Render 构建前端失败 | 确认 `frontend/package-lock.json` 已提交，`rootDir: frontend` 正确；查看构建日志 |
| 后端端口/健康检查失败 | 确认 `backend/Dockerfile` 启动命令使用 `${PORT:-8000}`；平台会注入 `PORT` |
| 首次访问很慢 | Render 免费 Web Service 空闲约 15 分钟休眠，唤醒需几十秒，属正常现象 |
| 页面数据是空的 | 检查 Neon 数据库是否连接成功；`DEMO_SEED=0` 时不会插入演示客户 |
| 想重命名仓库 | 在 GitHub 设置里重命名后，Render 会自动跟随；仓库名不影响部署 |

## 重要限制

- Render 免费 Web Service 会在空闲后休眠，唤醒有延迟；Neon 免费套餐有计算额度及存储限制，长期不用的项目可能被暂停，需要在 Neon 控制台恢复。
- 当前项目**没有登录认证和细粒度权限**，任何知道网址的人都能读写数据，不应存放真实客户隐私或商业机密。
- Agent 目前只是任务与审批工作流，不代表已接入真实模型执行；批准任务不会自动发帖、发消息或发邮件。
- 后续接入真实 AI 时，API Key 必须放在服务端环境变量（不要写进前端代码），并增加任务执行、限流、权限与审计。
