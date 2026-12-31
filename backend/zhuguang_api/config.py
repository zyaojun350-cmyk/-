"""环境配置与业务常量。所有可变部署参数集中在这里。"""
import os
from pathlib import Path

VERSION = "1.3.0"
BASE_DIR = Path(__file__).resolve().parent.parent
SCHEMA_PATH = BASE_DIR / "schema.sql"

DB = os.getenv("DATABASE_URL", "postgresql://zhuguang:local-dev-only-change-me@localhost:5432/zhuguang")
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "zhuguang-local-dev")
AUTH_SECRET = os.getenv("AUTH_SECRET", "local-dev-secret:" + ADMIN_PASSWORD)
TOKEN_TTL_HOURS = int(os.getenv("TOKEN_TTL_HOURS", "168"))
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "20"))
MAX_UPLOAD_BYTES = MAX_UPLOAD_MB * 1024 * 1024
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:5173")

MAX_PRICE_ROWS = 5000
MAX_SHEET_ROWS = 20000

ASSET_CATEGORIES = ["产品图", "产品资料", "公司资料", "认证证书", "案例图", "营销素材", "报价表", "其他"]
ALLOWED_ASSET_EXTS = {
    ".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp", ".pdf", ".doc", ".docx",
    ".xls", ".xlsx", ".xlsm", ".csv", ".txt", ".ppt", ".pptx", ".zip",
}
PRICE_LIST_EXTS = {".xlsx", ".xlsm", ".xls", ".csv", ".tsv", ".pdf"}
ALLOWED_CURRENCIES = {"USD", "EUR", "AUD", "GBP", "CNY"}
INQUIRY_STATUSES = {"new", "following", "quoted", "won", "lost", "paused"}
INQUIRY_PRIORITIES = {"low", "normal", "high"}
QUOTE_STATUSES = {"draft", "sent", "accepted", "rejected", "expired"}
MARKETING_STATUSES = {"planned", "draft", "ready", "published", "cancelled"}
