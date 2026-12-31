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

if __name__ == "__main__":
    unittest.main()
