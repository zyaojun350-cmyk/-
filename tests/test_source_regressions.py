from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class SourceRegressionTests(unittest.TestCase):
    def test_new_agent_task_enters_approval_queue(self):
        source = (ROOT / "backend" / "app.py").read_text(encoding="utf-8")
        self.assertIn("VALUES (%s,%s,%s,%s,'needs_approval',true) RETURNING *", source)
        self.assertIn("status='needs_approval' RETURNING *", source)

    def test_demo_seed_uses_single_parameter_tuple(self):
        source = (ROOT / "backend" / "app.py").read_text(encoding="utf-8")
        self.assertIn('"European Home Retailer"', source)
        self.assertIn('conn.execute("""INSERT INTO leads', source)

    def test_frontend_reports_approval_errors(self):
        source = (ROOT / "frontend" / "src" / "App.tsx").read_text(encoding="utf-8")
        self.assertIn("if(!r.ok)", source)
        self.assertIn("审批失败", source)

    def test_backend_initializes_schema_on_startup(self):
        source = (ROOT / "backend" / "app.py").read_text(encoding="utf-8")
        self.assertIn("SCHEMA_PATH = Path(__file__).with_name(\"schema.sql\")", source)
        self.assertIn("def init_schema():", source)
        self.assertIn("init_schema()", source)
        self.assertTrue((ROOT / "backend" / "schema.sql").exists())
        # 后端构建上下文必须自带 schema.sql（Render 的 rootDir 是 backend）
        self.assertEqual(
            (ROOT / "backend" / "schema.sql").read_text(encoding="utf-8"),
            (ROOT / "db" / "schema.sql").read_text(encoding="utf-8"),
        )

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

    def test_cors_origins_are_trimmed(self):
        source = (ROOT / "backend" / "app.py").read_text(encoding="utf-8")
        self.assertIn('o.strip().rstrip("/")', source)

    def test_frontend_build_dependencies_present(self):
        package = (ROOT / "frontend" / "package.json").read_text(encoding="utf-8")
        self.assertIn('"@types/react"', package)
        self.assertIn('"@types/react-dom"', package)
        self.assertTrue((ROOT / "frontend" / "package-lock.json").exists())
        self.assertTrue((ROOT / "frontend" / "src" / "vite-env.d.ts").exists())


if __name__ == "__main__":
    unittest.main()
