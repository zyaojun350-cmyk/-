from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class SourceRegressionTests(unittest.TestCase):
    def test_new_agent_task_enters_approval_queue(self):
        source = (ROOT / "backend" / "zhuguang_api" / "routers" / "agents.py").read_text(encoding="utf-8")
        self.assertIn("VALUES (%s,%s,%s,%s,'needs_approval',true) RETURNING *", source)
        self.assertIn("status='needs_approval' RETURNING *", source)

    def test_demo_seed_uses_single_parameter_tuple(self):
        source = (ROOT / "backend" / "zhuguang_api" / "main.py").read_text(encoding="utf-8")
        self.assertIn('"European Home Retailer"', source)
        self.assertIn('conn.execute("""INSERT INTO leads', source)
        self.assertIn('DEMO_SEED', source)

    def test_frontend_reports_approval_errors(self):
        agents = (ROOT / "frontend" / "src" / "pages" / "Agents.tsx").read_text(encoding="utf-8")
        approvals = (ROOT / "frontend" / "src" / "pages" / "Approvals.tsx").read_text(encoding="utf-8")
        self.assertIn("审批失败", approvals)
        self.assertIn("拒绝失败", approvals)
        self.assertIn("apiJson", agents)
        self.assertIn("审批失败", agents)

    def test_backend_initializes_schema_on_startup(self):
        config = (ROOT / "backend" / "zhuguang_api" / "config.py").read_text(encoding="utf-8")
        db = (ROOT / "backend" / "zhuguang_api" / "db.py").read_text(encoding="utf-8")
        main = (ROOT / "backend" / "zhuguang_api" / "main.py").read_text(encoding="utf-8")
        self.assertIn('SCHEMA_PATH = BASE_DIR / "schema.sql"', config)
        self.assertIn("def init_schema():", db)
        self.assertIn("init_schema()", main)
        self.assertTrue((ROOT / "backend" / "schema.sql").exists())
        # 后端构建上下文必须自带 schema.sql（Render 的 rootDir 是 backend）
        self.assertEqual(
            (ROOT / "backend" / "schema.sql").read_text(encoding="utf-8"),
            (ROOT / "db" / "schema.sql").read_text(encoding="utf-8"),
        )

    def test_business_api_requires_login(self):
        main = (ROOT / "backend" / "zhuguang_api" / "main.py").read_text(encoding="utf-8")
        auth = (ROOT / "backend" / "zhuguang_api" / "auth.py").read_text(encoding="utf-8")
        self.assertIn('@app.post("/api/auth/login")', main)
        self.assertIn('api = APIRouter(prefix="/api", dependencies=[Depends(require_auth)])', main)
        self.assertIn("raise HTTPException(401", auth)
        self.assertIn("hmac.compare_digest", auth)

    def test_new_business_modules_are_mounted(self):
        main = (ROOT / "backend" / "zhuguang_api" / "main.py").read_text(encoding="utf-8")
        for module in ("inquiries", "assets", "price_lists", "quotes", "marketing"):
            self.assertIn(module, main)
            self.assertTrue((ROOT / "backend" / "zhuguang_api" / "routers" / f"{module}.py").exists())
        self.assertIn('@router.post("/price-lists")', (ROOT / "backend" / "zhuguang_api" / "routers" / "price_lists.py").read_text(encoding="utf-8"))

    def test_frontend_is_modularized(self):
        src = ROOT / "frontend" / "src"
        for name in ("api.ts", "ui.tsx", "Login.tsx", "pages/Dashboard.tsx", "pages/Leads.tsx", "pages/Inquiries.tsx", "pages/Quotes.tsx", "pages/QuoteBuilder.tsx", "pages/Library.tsx", "pages/Marketing.tsx", "pages/Analytics.tsx", "pages/Agents.tsx", "pages/Approvals.tsx"):
            self.assertTrue((src / name).exists(), name)
        self.assertIn("localStorage", (src / "api.ts").read_text(encoding="utf-8"))

    def test_backend_dockerfile_uses_platform_port(self):
        dockerfile = (ROOT / "backend" / "Dockerfile").read_text(encoding="utf-8")
        self.assertIn("${PORT:-8000}", dockerfile)
        self.assertIn("sh\", \"-c\"", dockerfile)

    def test_render_blueprint_is_deployable(self):
        blueprint = (ROOT / "render.yaml").read_text(encoding="utf-8")
        self.assertIn("rootDir: backend", blueprint)
        self.assertIn("rootDir: frontend", blueprint)
        self.assertIn("healthCheckPath: /health", blueprint)
        self.assertIn("npm ci && npm run build", blueprint)
        self.assertIn("runtime: static", blueprint)
        self.assertIn("region: ohio", blueprint)
        self.assertIn("databases:", blueprint)
        self.assertIn("fromDatabase:", blueprint)
        self.assertIn("CORS_ORIGINS", blueprint)
        self.assertIn("VITE_API_BASE", blueprint)
        self.assertIn("ADMIN_USERNAME", blueprint)
        self.assertIn("ADMIN_PASSWORD", blueprint)
        self.assertIn("AUTH_SECRET", blueprint)
        self.assertIn("sync: false", blueprint)
        # 密码与签名密钥不能写死在仓库里
        self.assertNotIn("ZhuGuang@Light2027", blueprint)

    def test_cors_origins_are_trimmed(self):
        source = (ROOT / "backend" / "zhuguang_api" / "main.py").read_text(encoding="utf-8")
        self.assertIn('o.strip().rstrip("/")', source)

    def test_frontend_build_dependencies_present(self):
        package = (ROOT / "frontend" / "package.json").read_text(encoding="utf-8")
        self.assertIn('"@types/react"', package)
        self.assertIn('"@types/react-dom"', package)
        self.assertTrue((ROOT / "frontend" / "package-lock.json").exists())
        self.assertTrue((ROOT / "frontend" / "src" / "vite-env.d.ts").exists())


if __name__ == "__main__":
    unittest.main()
