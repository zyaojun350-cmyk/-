# 追光 V1.2 免费部署说明（Render 一键部署）

> 默认方案：`render.yaml` 会同时创建 **Render 免费 PostgreSQL**（`zhuguang-db`，1 GB，**创建后 30 天到期**）并把连接串自动注入后端，因此不需要再手动建库或填写 `DATABASE_URL`。
> 想长期免费使用，建议改用 Neon（见文末「切换到 Neon」）。

## 服务组成

| 服务 | 平台 | 说明 |
|---|---|---|
| `zhuguang-db` | Render Postgres（free，ohio） | 1 GB 存储；**创建 30 天后到期**，到期后 14 天宽限期内可升级付费保留数据，逾期删除 |
| `zhuguang-api` | Render Web Service（Docker，free，ohio） | FastAPI 后端，读取平台注入的 `$PORT`，启动时自动建表；`DATABASE_URL` 自动来自 `zhuguang-db` |
| `zhuguang-web` | Render Static Site（free） | React/Vite 构建后的静态前端（静态站点不支持 `region` 字段，由 Render 全球 CDN 提供） |

`render.yaml` 预设了默认域名：

- 前端：`https://zhuguang-web.onrender.com`
- 后端：`https://zhuguang-api.onrender.com`

如果创建时某个子域名已被占用、Render 分配了不同的实际地址，请创建后在服务 **Environment** 中把 `CORS_ORIGINS`（后端）和 `VITE_API_BASE`（前端）改成实际地址，然后重新部署。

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

## 第 2 步：Render 一键 Blueprint

1. 打开 <https://dashboard.render.com/>，用 GitHub 账号登录并授权访问仓库。
2. 点击 **New + → Blueprint**，选择仓库 `zyaojun350-cmyk/-`，Blueprint 文件保持默认 `render.yaml`。
3. 核对将创建的资源：`zhuguang-db`、`zhuguang-api`、`zhuguang-web`。正常情况下无需填写任何环境变量（渲染配置已包含数据库连接和默认域名）。
4. 点击 Apply / Create，等待部署完成（首次约 3–8 分钟；数据库、后端、前端会依次就绪）。
5. 如果 Render 提示某个服务名/子域名被占用，或实际访问地址与上面不同，请按「服务组成」中的说明更新 `CORS_ORIGINS`、`VITE_API_BASE` 后重新部署前端。

## 第 3 步：验证

1. 打开 `https://<后端域名>/health`，应返回类似：

   ```json
   {"status":"ok","database":"connected","leads":2,"version":"1.2.0"}
   ```

   若返回 `503`，说明数据库连接失败：查看 `zhuguang-api` 的 Logs 和 `zhuguang-db` 状态；确认 API 与数据库都在 `ohio`、数据库未被删除或到期。

2. 打开 `https://<前端域名>/`，工作台应显示客户总数 2（首次建表自动插入的演示客户）、阶段分布和最近客户。
3. 到「客户 CRM」新增一个客户并搜索；到「AI Agent 中心」创建一个任务，再到「审批中心」批准/拒绝，刷新后状态应保持。
4. 回到 `/health`，`leads` 数量应随新增客户变化，说明前后端与数据库已连通。

## 环境变量汇总

| 变量 | 所属服务 | 值 | 说明 |
|---|---|---|---|
| `DATABASE_URL` | `zhuguang-api` | 自动来自 `zhuguang-db`（`fromDatabase`） | 无需手动填写；若改用 Neon，可按文末步骤替换 |
| `CORS_ORIGINS` | `zhuguang-api` | `https://zhuguang-web.onrender.com` | 允许跨域的前端来源；多个用英文逗号分隔，后端会自动去掉空格和末尾 `/` |
| `VITE_API_BASE` | `zhuguang-web` | `https://zhuguang-api.onrender.com` | 前端构建时注入的后端公网地址，末尾不要带 `/`；修改后需重新部署前端 |
| `DEMO_SEED` | `zhuguang-api` | 未设置（默认开启） | 设为 `0` 时，客户表为空也不再插入演示客户 |

## 切换到 Neon（长期免费方案）

Render 免费 Postgres 30 天到期；若想长期使用：

1. 打开 <https://console.neon.tech/> 登录，新建项目，复制 **pooled** 连接串（必须包含 `sslmode=require`）。
2. 打开 `zhuguang-api` 服务 → **Environment** → 把 `DATABASE_URL` 改为 Neon 连接串 → Save Changes（服务会自动重启）。
3. 如果以后还会用 Blueprint 同步，请同时更新仓库 `render.yaml`：删除 `databases:` 段，把 `DATABASE_URL` 改为 `- key: DATABASE_URL` + `sync: false`，并把 Neon 连接串填入 Render 控制台，避免被 Blueprint 覆盖回 Render Postgres。
4. 验证：`/health` 返回 `database: connected`；Neon 中会自动建好表。Neon 免费套餐有计算额度及存储限制。

## 常见问题

| 现象 | 原因 / 处理 |
|---|---|
| 前端页面打开但提示「暂时无法连接后端」 | `VITE_API_BASE` 未填/填错，或后端休眠唤醒中。检查后端 `/health`，确认地址后重新部署前端 |
| 浏览器控制台 CORS 报错 | `CORS_ORIGINS` 与前端实际访问域名不一致（含 `https://`、无末尾 `/`）。修改后 Render 会自动重启后端 |
| `/health` 返回 503 | 数据库连接失败：查看 API Logs 与数据库状态；若使用 Neon，核对连接串、密码、`sslmode` |
| Render 构建前端失败 | 确认 `frontend/package-lock.json` 已提交，`rootDir: frontend` 正确；查看构建日志 |
| 后端端口/健康检查失败 | 确认 `backend/Dockerfile` 启动命令使用 `${PORT:-8000}`；平台会注入 `PORT` |
| 首次访问很慢 | Render 免费 Web Service 空闲约 15 分钟休眠，唤醒需几十秒，属正常现象 |
| 数据库 30 天后不可用 | Render 免费 Postgres 到期；在到期前按「切换到 Neon」迁移，或在 Render 升级付费数据库（宽限期 14 天内数据可保留） |
| 页面数据是空的 | 检查数据库是否连接成功；`DEMO_SEED=0` 时不会插入演示客户 |
| 仓库重命名 | 在 GitHub 设置里重命名后，Render 会自动跟随；仓库名不影响部署 |
| 推送代码后线上没有自动更新 | 当前 Blueprint 是通过 Public Git Repository URL 创建的，不在 Render 自动部署范围内；到 Blueprint 页面点 **Manual sync**，或连接 GitHub 仓库后重新创建 Blueprint |

## 重要限制

- Render 免费 Web Service 会在空闲后休眠，唤醒有延迟；**Render 免费 Postgres 30 天后到期**（宽限 14 天，之后删除），长期使用请迁移 Neon 或升级付费。
- 通过公开仓库 URL 创建的 Blueprint 需要手动同步：推送新代码后到 Render 的 Blueprint 页面点 **Manual sync**（或连接 GitHub 账号后再创建以启用自动部署）。
- 当前项目**没有登录认证和细粒度权限**，任何知道网址的人都能读写数据，不应存放真实客户隐私或商业机密。
- Agent 目前只是任务与审批工作流，不代表已接入真实模型执行；批准任务不会自动发帖、发消息或发邮件。
- 后续接入真实 AI 时，API Key 必须放在服务端环境变量（不要写进前端代码），并增加任务执行、限流、权限与审计。
