"""报价表解析：Excel (.xlsx/.xlsm/.xls)、CSV/TSV；PDF 仅保存文件。

只在需要时导入 openpyxl / xlrd，CSV 解析仅依赖标准库，方便单元测试。
"""
import csv
import io
import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
from typing import Optional

from .config import MAX_PRICE_ROWS, MAX_SHEET_ROWS

HEADER_SYNONYMS = {
    "sku": ["sku", "型号", "产品型号", "货号", "编号", "产品编号", "itemno", "item no", "model", "model no", "产品代码", "款号", "产品货号"],
    "name": ["产品名称", "品名", "名称", "产品", "商品名称", "name", "product", "product name", "商品", "产品名"],
    "description": ["描述", "规格", "规格型号", "规格参数", "说明", "description", "spec", "specification", "参数", "产品描述", "材质", "尺寸", "规格说明"],
    "unit": ["单位", "unit", "计量单位", "计价单位"],
    "price": ["单价", "价格", "报价", "含税单价", "unit price", "price", "fob", "fob价", "fob价格", "美元价", "人民币价", "单价usd", "单价rmb", "单价cny", "销售价", "出厂价"],
    "currency": ["币种", "货币", "currency"],
    "moq": ["起订量", "moq", "最小起订量", "最小订单量", "起订"],
    "notes": ["备注", "备注说明", "notes", "remark", "remarks", "note"],
}
HEADER_FIELD_ORDER = ["sku", "currency", "moq", "price", "unit", "notes", "description", "name"]


def _norm_header(value) -> str:
    return re.sub(r"[\s_\-（）()【】\[\]：:/\\.]+", "", str(value or "")).lower()


def classify_header(cell) -> Optional[str]:
    text = _norm_header(cell)
    if not text:
        return None
    for field, synonyms in HEADER_SYNONYMS.items():
        for syn in synonyms:
            if text == _norm_header(syn):
                return field
    for field in HEADER_FIELD_ORDER:
        for syn in HEADER_SYNONYMS[field]:
            needle = _norm_header(syn)
            if len(needle) >= 2 and needle in text:
                return field
    return None


def _cell_str(value) -> str:
    if value is None:
        return ""
    if isinstance(value, float):
        if value.is_integer():
            return str(int(value))
        return ("%.6f" % value).rstrip("0").rstrip(".")
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    return str(value).strip()


def _parse_price(value) -> Optional[Decimal]:
    text = _cell_str(value).replace(",", "").replace("，", "")
    if not text:
        return None
    match = re.search(r"-?\d+(?:\.\d+)?", text)
    if not match:
        return None
    try:
        number = Decimal(match.group(0)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    except (InvalidOperation, ValueError):
        return None
    if number < 0 or number > Decimal("999999999999.99"):
        return None
    return number


def _parse_currency(value) -> Optional[str]:
    text = _cell_str(value).upper().replace(" ", "")
    if not text:
        return None
    if "AUD" in text or "A$" in text or "澳元" in text:
        return "AUD"
    if "EUR" in text or "€" in text or "欧元" in text:
        return "EUR"
    if "GBP" in text or "£" in text or "英镑" in text:
        return "GBP"
    if "CNY" in text or "RMB" in text or "¥" in text or "￥" in text or "人民币" in text or "元" in text:
        return "CNY"
    if "USD" in text or "US$" in text or "$" in text or "美元" in text:
        return "USD"
    return None


def find_price_header(rows):
    best = None
    for idx, row in enumerate(rows[:15]):
        mapping = {}
        for col_idx, cell in enumerate(row or []):
            field = classify_header(cell)
            if field and field not in mapping:
                mapping[field] = col_idx
        if ("name" in mapping or "sku" in mapping) and "price" in mapping:
            if best is None or len(mapping) > len(best[1]):
                best = (idx, mapping)
    return best


def build_price_items(rows):
    found = find_price_header(rows)
    if not found:
        return None
    header_idx, mapping = found
    headers = [_cell_str(c) for c in (rows[header_idx] or [])]
    items, skipped = [], 0
    for row in rows[header_idx + 1:]:
        if not row or all(_cell_str(c) == "" for c in row):
            continue

        def get(field):
            col = mapping.get(field)
            if col is None or col >= len(row):
                return ""
            return _cell_str(row[col])

        name = get("name") or get("sku")
        if not name:
            skipped += 1
            continue
        raw = {}
        for col_idx, header in enumerate(headers):
            if header:
                raw[header] = _cell_str(row[col_idx]) if col_idx < len(row) else ""
        items.append({
            "sku": get("sku")[:120] or None,
            "name": name[:300],
            "description": get("description")[:1000] or None,
            "unit": get("unit")[:40] or None,
            "price": _parse_price(get("price")),
            "currency": _parse_currency(get("currency")),
            "moq": get("moq")[:120] or None,
            "notes": get("notes")[:500] or None,
            "raw": raw,
        })
        if len(items) >= MAX_PRICE_ROWS:
            break
    return {"headers": headers, "items": items, "skipped": skipped}


def _rows_result(parsed, sheet_name: Optional[str] = None):
    label = f"工作表「{sheet_name}」" if sheet_name else "文件"
    if not parsed:
        return {"status": "unparsed", "message": "未找到可识别的表头（需要包含 产品名称/型号 与 单价 等列）", "items": []}
    items, skipped = parsed["items"], parsed["skipped"]
    if not items:
        return {"status": "unparsed", "message": f"{label}已识别表头，但没有有效产品行（请检查产品名称和单价列）", "items": []}
    message = f"{label}解析出 {len(items)} 行"
    if skipped:
        message += f"，跳过 {skipped} 行"
    if len(items) >= MAX_PRICE_ROWS:
        message += f"（已达到单次上限 {MAX_PRICE_ROWS} 行）"
    return {"status": "parsed", "message": message, "items": items, "sheet": sheet_name}


def parse_price_file(filename: str, data: bytes) -> dict:
    ext = Path(filename).suffix.lower()
    if ext == ".pdf":
        return {"status": "file_only", "message": "PDF 已保存；PDF 不解析产品明细，可下载查看或手动添加产品行", "items": []}
    if ext in (".xlsx", ".xlsm"):
        from openpyxl import load_workbook

        workbook = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
        try:
            for sheet in workbook.worksheets:
                rows = []
                for idx, row in enumerate(sheet.iter_rows(values_only=True)):
                    rows.append(list(row))
                    if idx + 1 >= MAX_SHEET_ROWS:
                        break
                parsed = build_price_items(rows)
                if parsed:
                    return _rows_result(parsed, sheet.title)
            return _rows_result(None)
        finally:
            workbook.close()
    if ext == ".xls":
        import xlrd

        book = xlrd.open_workbook(file_contents=data)
        for sheet in book.sheets():
            rows = [[sheet.cell_value(r, c) for c in range(sheet.ncols)] for r in range(min(sheet.nrows, MAX_SHEET_ROWS))]
            parsed = build_price_items(rows)
            if parsed:
                return _rows_result(parsed, sheet.name)
        return _rows_result(None)
    if ext in (".csv", ".tsv"):
        text = None
        for encoding in ("utf-8-sig", "gb18030", "utf-16", "big5"):
            try:
                text = data.decode(encoding)
                break
            except UnicodeDecodeError:
                continue
        if text is None:
            text = data.decode("utf-8", "replace")
        try:
            dialect = csv.Sniffer().sniff(text[:8192], delimiters=",;\t|")
        except Exception:
            dialect = csv.excel
        rows = []
        for idx, row in enumerate(csv.reader(io.StringIO(text), dialect)):
            rows.append(row)
            if idx + 1 >= MAX_SHEET_ROWS:
                break
        return _rows_result(build_price_items(rows))
    return {"status": "file_only", "message": "该文件格式仅保存，不解析明细", "items": []}
