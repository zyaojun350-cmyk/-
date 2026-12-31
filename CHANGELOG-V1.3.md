# V1.3 变更记录（业务后台版，不含真实 AI）

本次目标：不接入真实 AI，先把资料上传、报价表解析、询盘、报价单、营销、数据分析等业务模块做成可用系统，方便后续自行上传资料和报价表。

## 新增功能

### 登录保护

- 单管理员登录：`POST /api/auth/login` 返回 HMAC 签名 Token；所有业务 `/api/*` 路由统一要求 `Authorization: Bearer <token>`，未登录返回 401。
- 前端新增登录页、登录态保持（`localStorage`）、退出登录；Token 失效时自动回到登录页。
- 新增环境变量：`ADMIN_USERNAME`、`ADMIN_PASSWORD`、`AUTH_SECRET`、`TOKEN_TTL_HOURS`。
- 生产环境通过 Render 设置密码和签名密钥；仓库只保留 `sync: false` 变量声明，不保存真实密钥。

### 资料图库

- 支持上传图片、PDF、Word、Excel、CSV、PPT、TXT、ZIP 等文件；单文件默认上限 20MB（`MAX_UPLOAD_MB`）。
- 文件二进制存入 PostgreSQL `assets.data`，不依赖 Render 临时磁盘；提供缩略图/预览、下载、分类筛选、搜索、修改元数据、删除。
- 文件被报价表引用时禁止直接删除，避免破坏报价表关联。

### 报价表上传与解析

- 支持 `.xlsx` / `.xlsm` / `.xls` / `.csv` / `.tsv`；PDF 仅保存文件，可下载。
- 中英文表头同义词识别（型号/SKU/Item No、产品名称/Product Name、规格/描述、单位、单价、币种、起订量/MOQ、备注）；表头须含产品名称或型号 + 单价。
- 多工作表自动跳过封面，取第一个可解析工作表；CSV 自动尝试 UTF-8、GB18030、UTF-16、Big5；单表最多 20000 行、最多解析 5000 个产品行。
- 解析结果保存为 `price_lists` 与 `price_items`（按上传顺序 `sort_order` 保存，避免同一时间戳排序错乱）。
- 支持手动添加/删除产品价格行、搜索、下载原始文件、删除整份报价表。

### 客户报价单

- 新建报价单：选择 CRM 客户或手填客户名、币种、有效期、备注；明细可从价格库选取，也可自定义行；服务端计算每行金额与合计。
- 报价单号格式 `ZG-YYMMDD-XXXX`；支持状态流转（草稿、已发送、已接受、已拒绝、已过期）。
- 支持导出 CSV（UTF-8 BOM、包含合计行）、修改状态/备注、删除。
- 删除客户时先解除报价单关联，不级联删除报价单。

### 询盘管理

- 列表、搜索、状态筛选，新增/编辑/删除；记录客户、联系人、邮箱、WhatsApp、国家、产品需求、数量、目标价、来源、状态、优先级、下次跟进时间和备注。
- 可关联已有 CRM 客户；客户删除后 `lead_id` 自动置空。

### 营销管理

- 营销计划列表、新增/编辑/删除；频道、内容、计划日期、状态、关联资料、备注。

### 工作台与数据分析

- 总览新增询盘数、报价单数、资料数/容量、报价表数/产品行数、最近上传资料。
- 数据分析页使用真实数据库聚合：客户阶段、客户国家、询盘状态、报价单状态与币种金额、资料分类/容量、营销状态、Agent 任务状态。

### 客户 CRM 补全

- 支持编辑客户（公司、联系人、国家、类型、邮箱、WhatsApp、需求、阶段、下次跟进、备注）、删除客户。
- 新增跟进记录弹窗：查看历史记录、新增记录（备注/电话/邮件/WhatsApp/会议等）。
- 列表新增阶段筛选。

## 代码结构重构

- 后端由单文件 `backend/app.py` 拆分为 `backend/zhuguang_api/` 包：`config`、`db`、`auth`、`models`、`utils`、`price_parser`、`main`、`routers/*`；`backend/app.py` 仅保留兼容入口 `uvicorn app:app`。
- 前端由单文件 `App.tsx` 拆分为 `api.ts`、`ui.tsx`、`Login.tsx`、`extra.css` 和 `pages/*`（每个业务页面一个文件）。
- 新增 `scripts/verify_local.py`、`tests/test_price_parser.py`、`docs/`（截图、示例报价表、验收报告）。
- `.gitignore` 排除依赖、构建产物、缓存；`backend/schema.sql` 与 `db/schema.sql` 保持完全一致。

## 数据表变化

`db/schema.sql` 新增/扩展（全部使用 `CREATE TABLE IF NOT EXISTS` 与 `ALTER TABLE ... ADD COLUMN IF NOT EXISTS`，可重复执行）：

- `assets`：新增 `category`、`mime_type`、`file_size`、`data BYTEA`、`updated_at`。
- `quotes`：新增 `customer_name`、`valid_until`、`updated_at`；沿用已有的 `quote_no`、`currency`、`status`、`total`、`notes`。
- 新表：`price_lists`、`price_items`、`quote_items`、`inquiries`、`marketing_items`。
- 旧表 `leads`、`activities`、`agent_tasks`、`quotes`、`assets`、`audit_logs` 保留并兼容旧数据。

> 升级时后端启动会自动执行幂等 schema，不需要手动迁移；已有演示客户和旧 Agent 任务保留。

## 修复 / 细节

- 同一批解析的价格行时间戳相同导致顺序不稳定：增加 `sort_order`，查询按 `sort_order` 排序。
- 演示客户种子仅在 `leads` 表为空且未设置 `DEMO_SEED=0` 时插入。
- 前端错误提示、空状态、上传校验和登录过期统一处理。
- 保留旧 Agent 任务登记 + 审批流程；界面明确提示「未接入真实 AI」。

## 验证记录

- 单元测试：`python -m unittest discover -s tests -v`（源码回归 + 报价表解析，共 17 项）。
- 后端 API 验收：`scripts/verify_local.py`，本地 PostgreSQL 16（嵌入式）实测 **45 项全部通过**（登录拦截、客户/跟进、询盘、资料上传下载、CSV/XLSX 多表/PDF 解析、手动价格行、报价单合计与 CSV 导出、营销、分析、Agent 审批、清理）。
- 前端构建：`npm run build` 通过（TypeScript + Vite）。
- 本地浏览器端到端（无头 Edge + CDP）：登录、客户跟进、资料上传、CSV 报价表上传解析、从价格库生成报价单、询盘/营销/分析页面均通过，**无控制台报错、无失败请求**；截图见 `docs/screenshots/`。
- 生产部署与线上验证结果见 [docs/V1.3-VERIFY.md](docs/V1.3-VERIFY.md)。

## 仍未实现

- 真实 AI 模型调用、Agent 自动执行与外部发送（邮件/WhatsApp/社媒）。
- 多用户、角色权限、操作人区分。
- 报价单 PDF/Word 导出（当前为 CSV）。
- Excel 复杂合并单元格/图片型报价表的智能识别（可手动补行或使用 PDF 仅保存）。
- 自动备份、监控告警、自定义域名。
