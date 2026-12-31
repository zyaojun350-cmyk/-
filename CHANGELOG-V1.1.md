# V1.1 修复记录

1. Agent 新任务状态由 `queued` 改为 `needs_approval`，与审批中心的待审批过滤和批准接口一致。
2. 演示客户初始化改为将全部 SQL 参数作为一个 tuple 传给 psycopg execute。
3. 前端审批操作检查 HTTP 响应状态，失败时提示用户。
4. 前端依赖从 `latest` 改为固定主次版本范围，减少不可预测升级。

验证边界：Python 语法检查通过；完整前端构建、PostgreSQL 联调和浏览器端到端测试未完成（当前执行环境无 Docker，npm 依赖安装未能在时限内完成）。
