from decimal import Decimal
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from zhuguang_api.price_parser import build_price_items, parse_price_file  # noqa: E402


class PriceParserTests(unittest.TestCase):
    def test_chinese_csv_headers_and_row_order(self):
        text = (
            "型号,产品名称,规格,单位,单价,币种,起订量,备注\n"
            "LX-001,嵌入式射灯,7W 3000K,件,12.50,USD,50,铝材\n"
            "LX-002,磁吸轨道灯,48V 12W,件,28,USD,20,\n"
        )
        result = parse_price_file("报价表.csv", text.encode("utf-8-sig"))
        self.assertEqual(result["status"], "parsed")
        self.assertEqual(len(result["items"]), 2)
        self.assertEqual([i["sku"] for i in result["items"]], ["LX-001", "LX-002"])
        self.assertEqual(result["items"][0]["name"], "嵌入式射灯")
        self.assertEqual(result["items"][0]["price"], Decimal("12.50"))
        self.assertEqual(result["items"][0]["unit"], "件")
        self.assertEqual(result["items"][1]["price"], Decimal("28.00"))

    def test_english_tab_separated_headers(self):
        text = "Item No\tProduct Name\tUnit Price\tUnit\tMOQ\tCurrency\nXL-100\tWall Lamp\t35.5\tpcs\t30\tEUR\n"
        result = parse_price_file("price-list.tsv", text.encode("utf-8"))
        self.assertEqual(result["status"], "parsed")
        item = result["items"][0]
        self.assertEqual(item["sku"], "XL-100")
        self.assertEqual(item["name"], "Wall Lamp")
        self.assertEqual(item["price"], Decimal("35.50"))
        self.assertEqual(item["currency"], "EUR")

    def test_gb18030_csv_is_decoded(self):
        text = "型号,产品名称,单价\nGB-1,筒灯,9.9\n"
        result = parse_price_file("gb.csv", text.encode("gb18030"))
        self.assertEqual(result["status"], "parsed")
        self.assertEqual(result["items"][0]["name"], "筒灯")

    def test_missing_price_column_reports_unparsed(self):
        result = parse_price_file("bad.csv", "型号,产品名称\nA,只有名称\n".encode("utf-8"))
        self.assertEqual(result["status"], "unparsed")
        self.assertEqual(result["items"], [])

    def test_pdf_is_saved_only(self):
        result = parse_price_file("quote.pdf", b"%PDF-1.4\n%%EOF\n")
        self.assertEqual(result["status"], "file_only")
        self.assertEqual(result["items"], [])

    def test_rows_without_name_are_skipped(self):
        parsed = build_price_items([
            ["型号", "产品名称", "单价"],
            ["S-0", "", "12"],
            ["", "", ""],
            ["", "", "12"],
            ["S-2", "台灯", "20"],
        ])
        self.assertIsNotNone(parsed)
        # 没有型号但有产品名称的行有效；没有名称且没有型号的行才跳过。
        self.assertEqual(len(parsed["items"]), 2)
        self.assertEqual(parsed["items"][0]["name"], "S-0")
        self.assertEqual(parsed["items"][1]["sku"], "S-2")
        self.assertEqual(parsed["skipped"], 1)


if __name__ == "__main__":
    unittest.main()
