# 追光 V1.3 免费部署说明（Render Blueprint）

> 默认方案：`render.yaml` 同时创建 **Render 免费 PostgreSQL**（`zhuguang-db`，1 GB，**创建后 30 天到期**）、Docker 后端和静态前端。
> V1.3 新增登录与资料上传；**部署时必须为后端设置 `ADMIN_PASSWORD` 和随机的 `AUTH_SECRET`**，否则会退回仅供本地使用的不安全默认值。

## 服务组成

| 服务 | 平台 | 说明 |
|---|---|---|
| `zhuguang-db` | Render Postgres（free，ohio） | 1 GB；**创建 30 天后到期**（当前实例到期日 2027-01-30），宽限期 14 天内可升级付费保留数据，逾期删除 |
| `zhuguang-api` | Render Web Service（Docker，free，ohio） | FastAPI 后端，读取平台 `$PORT`，启动时自动建表；`DATABASE_URL` 自动来自 `zhuguang-db` |
| `zhuguang-web` | Render Static Site（free） | React/Vite 构建产物（静态站点不支持 `region`，由 Render CDN 提供） |

预设域名：

- 前端：<https://zhuguang-web.onrender.com/>
- 后端：<https://zhuguang-api.onrender.com/>（健康检查 `/health`）

如果创建时子域名被占用、Render 分配了别的地址，请到对应服务的 **Environment** 修改 `CORS_ORIGINS`（后端）与 `VITE_API_BASE`（前端），再重新部署。

## 环境变量

| 变量 | 服务 | 值 | 说明 |
|---|---|---|---|
| `DATABASE_URL` | `zhuguang-api` | 自动来自 `zhuguang-db`（`fromDatabase`） | 如需改用 Neon 再手动替换 |
| `CORS_ORIGINS` | `zhuguang-api` | `https://zhuguang-web.onrender.com` | 允许的前端来源，多个用英文逗号分隔；后端自动去空格和末尾 `/` |
| `ADMIN_USERNAME` | `zhuguang-api` | `admin` | 管理员账号（可在 Render 改成别的） |
| `ADMIN_PASSWORD` | `zhuguang-api` | **部署时填写强密码**（`sync: false`，不进仓库） | 登录密码；修改后所有旧 Token 失效 |
| `AUTH_SECRET` | `zhuguang-api` | **部署时填写随机长字符串**（`sync: false`，不进仓库） | Token 签名密钥；可用 `python -c "import secrets; print(secrets.token_urlsafe(48))"` 生成 |
| `TOKEN_TTL_HOURS` | `zhuguang-api` | `168` | 登录有效期（小时），默认 7 天 |
| `MAX_UPLOAD_MB` | `zhuguang-api` | `20` | 单文件上传上限（MB） |
| `DEMO_SEED` | `zhuguang-api` | 未设置（默认开启） | 设为 `0` 时，客户表为空也不插入 2 条演示客户 |
| `VITE_API_BASE` | `zhuguang-web` | `https://zhuguang-api.onrender.com` | 前端构建时注入的后端地址，末尾不要带 `/`；修改后需重新部署前端 |

> `ADMIN_PASSWORD` 与 `AUTH_SECRET` 使用 `sync: false`：首次创建 Blueprint 时 Render 会要求填值；对已有 Blueprint 做 Manual sync 时，如果 Render 要求填写，请填入与 `zhuguang-api → Environment` 中相同的值。不要把真实密码或密钥写进 `render.yaml` 或 Git 仓库。

## 仓库结构

```text
README.md
DEPLOY-FREE.md
CHANGELOG-V1.3.md
render.yaml
docker-compose.yml
.gitignore
backend/{Dockerfile, app.py, requirements.txt, schema.sql, zhuguang_api/...}
frontend/{package.json, package-lock.json, Dockerfile, index.html, vite.config.ts, tsconfig.json, src/...}
db/schema.sql
scripts/verify_local.py
tests/...
docs/...
```

不应提交：`node_modules/`、`dist/`、`.pytest_cache/`、`__pycache__/`、`.env`、`*.zip`、`*.tsbuildinfo`（已在 `.gitignore` 中排除）。

## 第 1 步：部署 / 更新 Blueprint

### 首次部署

1. 打开 <https://dashboard.render.com/>，用 GitHub 账号登录并授权仓库。
2. **New + → Blueprint**，选择仓库 `zyaojun350-cmyk/-`，Blueprint 文件保持 `render.yaml`。
3. 核对将创建 `zhuguang-db`、`zhuguang-api`、`zhuguang-web`；按上表填写 `ADMIN_PASSWORD` 与 `AUTH_SECRET`。
4. 点击 Apply / Create，等待构建完成（首次约 3–8 分钟；Docker 会安装 FastAPI、psycopg、python-multipart、openpyxl、xlrd）。

### 已存在实例的更新（当前情况）

当前线上 Blueprint 是通过 **Public Git Repository URL** 创建的，不在 Render 的 GitHub 自动部署范围内：

1. 在 `zhuguang-api` → **Environment** 确认/添加 `ADMIN_USERNAME=admin`、`ADMIN_PASSWORD`、`AUTH_SECRET`、`TOKEN_TTL_HOURS=168`、`MAX_UPLOAD_MB=20`，保存。
2. 把最新代码推送到 GitHub 默认分支。
3. 打开 Render 的 Blueprint 页面（`zhuguang`，ID `exs-dcqtlpl9el5s73a5r640`），点击 **Manual sync**；如弹出 `sync: false` 变量表单，填入第 1 步相同的值。
4. 等待 `zhuguang-api` 重新构建（Docker 缓存失效、安装新依赖）与 `zhuguang-web` 重新构建静态站点。
   - 如果 Manual sync 提示「Resources already up to date」但前端仍是旧页面，请到 `zhuguang-web → Manual Deploy → Deploy latest commit` 手动部署前端；只在 Environment 保存变量时 Render 会自动部署后端，不一定会部署静态站点。
5. 验证：`/health` 返回 `"version":"1.3.0"`，日志没有启动报错。

## 第 2 步：验证

1. **健康检查**：

   ```json
   {"status":"ok","database":"connected","leads":2,"version":"1.3.0"}
   ```

   返回 503 表示数据库连接失败，检查 API Logs 与 `zhuguang-db` 状态。

2. **登录保护**：未登录直接访问 `/api/leads` 应返回 401；打开前端应看到登录页；用 `ADMIN_USERNAME` / `ADMIN_PASSWORD` 登录后进入总览。
3. **业务走查**：
   - 工作台总览显示 2 位演示客户，9 个导航页均能打开；
   - 客户 CRM 能新增/编辑/删除/搜索/查看并新增跟进记录；
   - 资料图库上传一张图片，能显示缩略图、预览、下载并删除；
   - 报价管理上传示例报价表（`docs/sample-price-list.xlsx`），应显示「已解析 4 行」，可查看产品价格行、手动添加/删除行；
   - 新建报价单：选客户 → 从报价表添加产品 → 保存，详情合计正确；导出 CSV 能打开；
   - 询盘管理、营销管理能新增/编辑/删除；数据分析能看到真实聚合；
   - 如果不需要保留验证数据，测试后删除；Agent 任务目前没有删除接口，验证时不要在生产创建测试任务。
4. 如测试数据影响使用：可先删除本系统内的业务测试数据；数据库层面的清理需通过 Render 内网或数据库客户端操作。

## 备份与数据存储

- **业务数据全部在 PostgreSQL**：客户、询盘、报价单、营销、Agent 任务，以及**上传的资料文件二进制**（`assets.data BYTEA`）。
- Render 免费数据库没有长期自动备份保障；当前容量 1 GB，上传资料会占用容量；到期前请迁移或升级，并自行导出/备份重要数据。
- 上传的文件不存放在容器本地磁盘，所以重新部署不会丢；但一旦数据库到期/删除，文件也会一起丢失。
- 建议：业务资料原件自己保留一份；不要上传超过 20MB 的单文件；定期检查总览里的资料容量。

## 切换到 Neon（长期免费方案）

Render 免费 Postgres 30 天到期；若想长期使用：

1. 在 <https://console.neon.tech/> 创建项目，复制 **pooled** 连接串（包含 `sslmode=require`）。
2. `zhuguang-api` → **Environment** → 把 `DATABASE_URL` 改为 Neon 连接串 → Save Changes（会重启服务）。
3. 如果以后仍用 Blueprint 同步，请同时更新仓库 `render.yaml`：删除 `databases:` 段，把 `DATABASE_URL` 改为 `- key: DATABASE_URL` + `sync: false`，并把 Neon 连接串填入 Render 控制台，避免被 Blueprint 覆盖。
4. `/health` 返回 `database: connected` 即成功；Neon 中会自动建表。注意 Neon 免费套餐的计算/存储额度。

## 常见问题

| 现象 | 原因 / 处理 |
|---|---|
| 前端提示用户名或密码错误 | Render 中 `ADMIN_PASSWORD` 填错或未保存；到 `zhuguang-api → Environment` 核对后保存，等重启再登录 |
| 登录后很快又要登录 | 修改过 `AUTH_SECRET` 或 `ADMIN_PASSWORD`；重新登录即可；检查 `TOKEN_TTL_HOURS` |
| 未登录能访问 `/api/leads` | 部署的不是 V1.3 代码（`/health` 看是否为 1.3.0）；检查 Manual sync 是否完成 |
| 上传提示 HTTP 413/413 | 文件超过 `MAX_UPLOAD_MB` 或平台代理限制；压缩文件或调高上限后重新部署 |
| 报价表显示「未解析」 | 前 15 行内没有可识别表头，或缺少产品名称/型号及单价列；按 [README](README.md) 的格式调整；PDF 不会解析明细 |
| 图片/文件打不开 | 重新登录（文件下载需要 Token）；若数据库已到期，需要迁移/升级后才有数据 |
| 前端打不开或 CORS 报错 | 核对 `CORS_ORIGINS` 与前端实际域名是否完全一致（含 `https://`、无末尾 `/`）；`VITE_API_BASE` 是否为后端真实地址；修改后重新部署 |
| `/health` 返回 503 | 数据库连接失败：查看 API Logs、数据库状态与到期时间；Neon 核对连接串、密码与 `sslmode` |
| 推送代码后线上没更新 | 当前 Blueprint 用 Public Git URL 创建，需在 Blueprint 页面点 **Manual sync**，或连接 GitHub 后重建 Blueprint |
| 免费服务打开很慢 | Render 免费 Web Service 约 15 分钟空闲休眠，首次唤醒需几十秒，属正常现象 |
| 数据库 30 天后不可用 | Render 免费 Postgres 到期；在到期前迁移 Neon 或升级付费数据库（宽限期 14 天内可保留数据） |
| 之前的测试数据 | 当前生产库有 2 条演示客户；如系统内不需要可编辑/删除。旧版留下的 1 条已拒绝 Agent 任务没有删除接口，可忽略 |

## 重要限制

- **单管理员**：没有多用户/角色权限；知道管理员密码的人可以读写和删除业务数据。
- **未接入真实 AI**：Agent 页面只是任务登记和人工审批，不会自动执行、发邮件或发消息。
- Render 免费 Web Service 会休眠；免费 Postgres 30 天到期；上传资料占数据库容量（1 GB）。
- 公开仓库 URL 创建的 Blueprint 需要手动同步代码。
- 后续接入真实 AI：API Key 只放服务端环境变量，不要写进前端；同时增加任务执行、限流、审计与二次确认。
