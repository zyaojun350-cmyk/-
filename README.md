# 追光 AI 外贸管理系统 V1.3（业务后台版）

> **范围说明**：V1.3 先把不含真实 AI 的业务后台搭完整——登录保护、客户 CRM、资料图库、报价表上传解析、客户报价单、询盘管理、营销计划和真实数据分析都可以使用。
> Agent 页面目前只做任务登记与人工审批，**没有接入真实 AI 模型，也不会自动发邮件、发 WhatsApp 或发布社媒**。

## 线上实例（Render，V1.3.0 已于 2026-12-31 上线）

- 前端：<https://zhuguang-web.onrender.com/>
- 后端健康检查：<https://zhuguang-api.onrender.com/health>
- 数据库：Render 免费 PostgreSQL `zhuguang-db`（ohio，1 GB），**2027-01-30 到期**；长期使用请按 [DEPLOY-FREE.md](DEPLOY-FREE.md) 迁移 Neon 或升级付费。
- 登录账号由后端环境变量 `ADMIN_USERNAME` / `ADMIN_PASSWORD` 配置（**生产密码不写入仓库**）。登录后 7 天内免重新登录。
- Render 免费 Web Service 空闲约 15 分钟后休眠，首次打开或唤醒需要等待几十秒。
- 当前 Blueprint 通过 Public Git Repository URL 创建，推送代码后需到 Render Blueprint 页面点 **Manual sync**；如果静态前端没有随之更新，再到 `zhuguang-web → Manual Deploy → Deploy latest commit`。
- V1.3 线上验收（24 项 API 检查 + 浏览器端到端、测试数据已清理）见 [docs/V1.3-VERIFY.md](docs/V1.3-VERIFY.md)。

## V1.3 功能

- **登录保护**：单管理员账号 + 签名 Token；所有 `/api/*` 业务接口必须携带 `Authorization: Bearer <token>`，未登录返回 401。
- **客户 CRM**：列表、搜索、阶段筛选、新增、编辑、删除、下一步跟进时间、卡片式快捷「跟进」；跟进记录可新增和查看。
- **询盘管理**：询盘列表、搜索、状态筛选，新增/编辑/删除；记录客户、联系方式、产品需求、数量、目标价、来源、优先级和下次跟进时间，可关联 CRM 客户。
- **资料图库**：多文件上传，支持图片、PDF、Word、Excel、CSV、PPT、TXT、ZIP；按分类筛选、关键词搜索、图片缩略图/预览、下载、删除；**文件二进制存储在 PostgreSQL**，Render 重启不丢。
- **报价表上传与解析**：上传 Excel（.xlsx/.xlsm/.xls）、CSV/TSV；自动识别中英文表头，多工作表时跳过封面找第一个可解析表；生成产品价格行（型号、名称、描述、单位、单价、币种、起订量、备注），按原始顺序保存；可手动加行/删行；PDF 仅保存文件可下载。
- **客户报价单**：选择 CRM 客户或手填客户名，设置币种、有效期、备注；可直接从价格库挑选产品生成明细，也可自定义价格行；服务端计算金额与合计；支持状态流转（草稿/已发送/已接受/已拒绝/已过期），**导出 CSV**（UTF-8 BOM，可直接用 Excel 打开），删除。
- **营销管理**：营销计划列表、新增/编辑/删除，渠道、计划日期、状态、关联资料。
- **工作台总览 & 数据分析**：从数据库真实聚合客户阶段、询盘状态、报价单状态与币种金额、资料数量与占用容量、资料分类、营销状态、Agent 任务状态。
- **AI Agent 任务 & 审批**：保留原有四类 Agent 的任务登记与人工批准/拒绝流程；页面和文档均明确当前未接入真实 AI 执行。

## 账号与安全

- 后端读取 `ADMIN_USERNAME`（默认 `admin`）、`ADMIN_PASSWORD`、`AUTH_SECRET`、`TOKEN_TTL_HOURS`（默认 168 小时）。
- 本地默认密码 `zhuguang-local-dev` **只用于本机开发**；线上必须在 Render 设置强密码和随机 `AUTH_SECRET`（见 [DEPLOY-FREE.md](DEPLOY-FREE.md)）。
- 当前是**单管理员**模式，没有多用户、角色和细粒度权限；多人使用请后续扩展。
- 修改 `ADMIN_PASSWORD` 或 `AUTH_SECRET` 后，已登录 Token 会失效，需要重新登录。
- 不要将密码、`AUTH_SECRET`、数据库连接串提交到仓库或发给无关人员。

## 使用流程（上传资料和报价表）

1. **登录** 系统。
2. 进入「**资料图库**」上传产品图、目录、公司资料、证书等，选择分类后点「上传」。
3. 进入「**报价管理 → 报价表与价格库**」，上传 Excel/CSV 报价表并核对解析出的产品行；解析失败的格式可下载原文件并手动添加产品行。
4. 进入「**客户 CRM**」录入或编辑客户；也可在「**询盘管理**」记录客户需求。
5. 在「**报价管理**」点「**新建报价单**」：选客户 → 从报价表价格库选产品或手动添加明细 → 保存。
6. 在报价单列表点「查看」，修改状态，点「**导出 CSV**」把报价单下载到本机。

### 报价表格式要求

- Excel/CSV 的**前 15 行内**要有表头，至少包含：**产品名称**（或型号/SKU）和**单价**。
- 支持中英文列名，例如：`型号 / SKU / Item No`、`产品名称 / Product Name`、`规格 / 描述 / Specification`、`单位 / Unit`、`单价 / Unit Price`、`币种 / Currency`、`起订量 / MOQ`、`备注 / Notes`。
- 参考示例：[docs/sample-price-list.xlsx](docs/sample-price-list.xlsx)、[docs/sample-price-list.csv](docs/sample-price-list.csv)（所有数据均为示例，上传前替换）。
- 单个文件最大默认 20MB（`MAX_UPLOAD_MB`），单份报价表最多解析 5000 行。
- CSV 自动尝试 UTF-8/BOM、GB18030、UTF-16、Big5 编码，推荐保存为带 BOM 的 UTF-8 CSV 或直接使用 Excel（.xlsx）。
- PDF 报价表目前只保存文件，不解析表格内容。

## 本地开发

### 方式 A：Docker Compose

```bash
docker compose up --build
```

- 前端：http://localhost:5173
- API 文档：http://localhost:8000/docs
- 健康检查：http://localhost:8000/health
- 本地默认登录：`admin` / `zhuguang-local-dev`（可在 `docker-compose.yml` 中通过环境变量覆盖）

### 方式 B：手动启动

后端（需要可用的 PostgreSQL，并设置 `DATABASE_URL`）：

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:DATABASE_URL = "postgresql://zhuguang:你的密码@localhost:5432/zhuguang"
$env:ADMIN_USERNAME = "admin"
$env:ADMIN_PASSWORD = "本地强密码"
$env:AUTH_SECRET = "本地随机签名密钥"
uvicorn app:app --reload --port 8000
```

前端：

```powershell
cd frontend
npm ci
npm run dev
```

前端默认请求 `http://localhost:8000`；可复制 `frontend/.env.example` 为 `.env` 并设置 `VITE_API_BASE`（Vite 开发端口默认 5173，需与后端 `CORS_ORIGINS` 一致）。
后端首次启动会自动执行幂等建表；`leads` 为空时插入 2 条演示客户（设置 `DEMO_SEED=0` 可关闭）。

### 本地验证

```powershell
# 1. 纯单元测试（标准库即可，无需安装依赖）
python -m unittest discover -s tests -v

# 2. 启动后端后，跑完整 API 验收（需 requests、openpyxl；测试数据会清理）
pip install requests openpyxl
$env:ZHUGUANG_TEST_BASE = "http://127.0.0.1:8000"
$env:ZHUGUANG_ADMIN_USER = "admin"
$env:ZHUGUANG_ADMIN_PASSWORD = "本地强密码"
python scripts/verify_local.py
```

- 说明：`scripts/verify_local.py` 会创建并清理客户/询盘/资料/报价表/报价单/营销计划；Agent 任务没有删除接口，会在测试库留下两条集成测试任务。
- 前端构建：`cd frontend; npm ci; npm run build`。
- 本地浏览器端到端结果与截图见 [docs/V1.3-VERIFY.md](docs/V1.3-VERIFY.md)。

## 项目结构

```text
backend/
  app.py                      # 兼容入口：uvicorn app:app
  Dockerfile / requirements.txt / schema.sql
  zhuguang_api/
    config.py                 # 环境变量、业务常量
    db.py                     # PostgreSQL 连接与幂等建表
    auth.py                   # 单管理员登录与 HMAC Token
    models.py                 # Pydantic 请求模型
    utils.py                  # 日期/币种/审计/文件名工具
    price_parser.py           # Excel/CSV 报价表解析
    main.py                   # FastAPI 应用、登录、健康检查、启动初始化
    routers/
      auth.py dashboard.py leads.py inquiries.py assets.py
      price_lists.py quotes.py marketing.py agents.py
frontend/
  src/
    main.tsx App.tsx Login.tsx api.ts ui.tsx style.css extra.css
    pages/
      Dashboard.tsx Leads.tsx Inquiries.tsx Quotes.tsx QuoteBuilder.tsx
      Library.tsx Marketing.tsx Analytics.tsx Agents.tsx Approvals.tsx
db/schema.sql                 # 数据库结构（与 backend/schema.sql 保持一致）
scripts/verify_local.py       # API 端到端验收脚本
tests/                        # 源码回归测试 + 报价表解析测试
docs/                         # 截图、示例报价表、验收报告
render.yaml                   # Render Blueprint
DEPLOY-FREE.md                # 免费部署与运维说明
CHANGELOG-V1.3.md             # 本次变更记录
```

## API 一览

除 `/health` 与 `/api/auth/login` 外，以下 `/api/*` 都需要 `Authorization: Bearer <token>`。错误响应为 `{"detail": "中文错误信息"}`。

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/health` | 公开健康检查（数据库连通性、客户数、版本） |
| POST | `/api/auth/login` | 登录，返回 `{token, username, expires_in}` |
| GET | `/api/auth/me` | 当前登录管理员 |
| GET | `/api/dashboard` | 总览统计（客户、询盘、报价单、资料、报价表、最近客户/资料） |
| GET | `/api/analytics` | 真实数据分析聚合 |
| GET/POST | `/api/leads` | 客户列表/搜索/新增（`q`、`stage` 参数） |
| PATCH/DELETE | `/api/leads/{id}` | 编辑/删除客户（删除时解除报价单关联） |
| GET/POST | `/api/leads/{id}/activities` | 跟进记录列表/新增 |
| GET/POST | `/api/inquiries` | 询盘列表（`q`、`status`）/新增 |
| PATCH/DELETE | `/api/inquiries/{id}` | 编辑/删除询盘 |
| GET | `/api/assets` | 资料列表（`category`、`q`） |
| POST | `/api/assets` | multipart 上传：`file`、`title`、`category`、`notes` |
| GET | `/api/assets/{id}/download` | 下载/预览资料文件（inline） |
| PATCH/DELETE | `/api/assets/{id}` | 修改资料元数据/删除（被报价表引用时返回 409） |
| GET | `/api/price-lists` | 报价表列表（`q`） |
| POST | `/api/price-lists` | multipart 上传并解析：`file`、`name`、`currency`、`notes` |
| GET/DELETE | `/api/price-lists/{id}` | 报价表详情（含 items）/删除（同时删除源文件） |
| POST | `/api/price-lists/{id}/items` | 手动添加产品价格行 |
| DELETE | `/api/price-items/{id}` | 删除产品价格行 |
| GET/POST | `/api/quotes` | 报价单列表（`q`、`status`）/新建（服务端计算金额） |
| GET/PATCH/DELETE | `/api/quotes/{id}` | 报价单详情/状态与备注更新/删除 |
| GET | `/api/quotes/{id}/export.csv` | 导出报价单 CSV |
| GET/POST | `/api/marketing` | 营销计划列表（`q`、`status`）/新增 |
| PATCH/DELETE | `/api/marketing/{id}` | 编辑/删除营销计划 |
| GET/POST | `/api/agents/tasks` | Agent 任务列表/登记新任务（进入待审批） |
| POST | `/api/agents/tasks/{id}/approve` | 批准任务（仅内部状态） |
| POST | `/api/agents/tasks/{id}/reject` | 拒绝任务（仅内部状态） |

交互式 API 文档：`/docs`（FastAPI 自带；业务接口可在页面右上角 Authorize 中填入 `Bearer <token>` 调试）。

## 数据存储与限制

- **资料文件存数据库**：`assets.data` 为 `BYTEA`，不依赖 Render 本地磁盘；因此重启不丢，但会占用数据库容量。当前 Render 免费库 1 GB，**2027-01-30 到期**，适合先用起来；文件较多时请迁移 Neon 付费/免费项目或升级 Render 数据库。
- 单文件默认最大 20MB（`MAX_UPLOAD_MB`）；建议图片/目录压缩后再上传。
- 单管理员登录；没有操作员权限区分；所有登录者都能删除业务数据，请定期备份。
- Render 免费 Web Service 约 15 分钟空闲休眠；首次唤醒需几十秒。
- 当前 Blueprint 由公开仓库 URL 创建，**推送后需 Manual sync**；如需自动部署，可在 Render 连接 GitHub 后重建 Blueprint。
- 真正接入 AI 时，API Key 必须放服务端环境变量，另做任务执行队列、限流、审计与二次确认；不要把 Key 写进前端。

## 版本记录

- [CHANGELOG-V1.3.md](CHANGELOG-V1.3.md)：登录保护、资料上传、报价表解析、报价单、询盘、营销、数据分析，前后端模块化重构
- [CHANGELOG-V1.2.md](CHANGELOG-V1.2.md)：部署可用性修复、构建修复、自动初始化数据库
- [CHANGELOG-V1.1.md](CHANGELOG-V1.1.md)：审批状态一致性等修复
