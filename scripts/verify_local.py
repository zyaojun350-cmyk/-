# -*- coding: utf-8 -*-
"""对本地（或测试环境）追光 V1.3 API 做端到端验收，结束后清理自己创建的数据。

用法（先启动后端）：
    pip install requests openpyxl
    set ZHUGUANG_TEST_BASE=http://127.0.0.1:8000
    set ZHUGUANG_ADMIN_USER=admin
    set ZHUGUANG_ADMIN_PASSWORD=你的本地管理员密码
    python scripts/verify_local.py

可选项：
    ZHUGUANG_EXPECT_DEMO_LEADS=0  当测试库关闭演示客户（DEMO_SEED=0）时使用。

说明：脚本会创建并删除客户、询盘、资料、报价表、报价单、营销计划；
Agent 任务没有删除接口，会留下两条“集成测试任务”及审批日志（仅用于本地测试库）。
不要把测试账号直接指向生产数据，除非你确认可以留下这些测试记录。
"""
import base64
import io
import json
import os
import sys
import time

import requests

sys.stdout.reconfigure(encoding="utf-8")
BASE = os.getenv("ZHUGUANG_TEST_BASE", "http://127.0.0.1:8000").rstrip("/")
ADMIN_USER = os.getenv("ZHUGUANG_ADMIN_USER", "admin")
ADMIN_PASS = os.getenv("ZHUGUANG_ADMIN_PASSWORD", "zhuguang-local-dev")
EXPECT_DEMO = os.getenv("ZHUGUANG_EXPECT_DEMO_LEADS", "1") not in ("0", "false", "no", "off")

results = []


def check(name, cond, extra=""):
    results.append((name, bool(cond)))
    print(("PASS " if cond else "FAIL ") + name + (f" :: {extra}" if extra else ""))
    if not cond:
        raise AssertionError(name + " " + str(extra))


def wait_health():
    for _ in range(60):
        try:
            r = requests.get(BASE + "/health", timeout=40)
            if r.status_code == 200:
                return r.json()
        except Exception:
            pass
        time.sleep(1)
    raise RuntimeError("server not ready: " + BASE)


health = wait_health()
check("health ok & version 1.3.0", health.get("status") == "ok" and health.get("version") == "1.3.0", health)

# ---- auth ----
r = requests.get(BASE + "/api/leads", timeout=10)
check("unauthenticated API is 401", r.status_code == 401, r.status_code)
r = requests.post(BASE + "/api/auth/login", json={"username": ADMIN_USER, "password": "wrong"}, timeout=10)
check("wrong password is 401", r.status_code == 401, r.status_code)
r = requests.post(BASE + "/api/auth/login", json={"username": ADMIN_USER, "password": ADMIN_PASS}, timeout=10)
check("login succeeds", r.status_code == 200 and r.json().get("token"), r.status_code)
TOKEN = r.json()["token"]
H = {"Authorization": "Bearer " + TOKEN}
r = requests.get(BASE + "/api/auth/me", headers=H, timeout=10)
check("auth/me", r.status_code == 200 and r.json().get("username") == ADMIN_USER, r.text[:100])

# ---- dashboard ----
r = requests.get(BASE + "/api/dashboard", headers=H, timeout=10)
check("dashboard", r.status_code == 200 and "total_leads" in r.json(), r.text[:120])
dash0 = r.json()
demo_count = len(requests.get(BASE + "/api/leads", headers=H, timeout=10).json())

created = {"leads": [], "inquiries": [], "assets": [], "price_lists": [], "quotes": [], "marketing": [], "tasks": []}

try:
    # ---- leads full cycle ----
    lead_payload = {"company_name": "集成测试客户", "contact_name": "Tester", "country": "Germany", "customer_type": "灯具批发商",
                    "email": "test@example.com", "interest": "测试需求", "stage": "new", "notes": "local integration test"}
    r = requests.post(BASE + "/api/leads", headers=H, json=lead_payload, timeout=10)
    check("create lead", r.status_code == 200 and r.json()["company_name"] == "集成测试客户", r.text[:200])
    lead = r.json(); created["leads"].append(lead["id"])
    r = requests.get(BASE + "/api/leads", headers=H, params={"q": "集成测试"}, timeout=10)
    check("search lead", r.status_code == 200 and any(x["id"] == lead["id"] for x in r.json()))
    upd = dict(lead_payload, stage="qualified", notes="updated by test")
    r = requests.patch(BASE + f"/api/leads/{lead['id']}", headers=H, json=upd, timeout=10)
    check("update lead", r.status_code == 200 and r.json()["stage"] == "qualified", r.text[:200])
    r = requests.post(BASE + f"/api/leads/{lead['id']}/activities", headers=H, json={"activity_type": "call", "summary": "首次电话沟通"}, timeout=10)
    check("add activity", r.status_code == 200, r.text[:200])
    r = requests.get(BASE + f"/api/leads/{lead['id']}/activities", headers=H, timeout=10)
    check("list activities", r.status_code == 200 and len(r.json()) == 1)

    # ---- inquiries ----
    inq_payload = {"customer_name": "集成测试询盘客户", "contact_name": "Alice", "country": "Australia", "product_interest": "磁吸轨道灯",
                   "quantity": "200 pcs", "target_price": "USD 20", "source": "网站", "status": "new", "priority": "high",
                   "notes": "test inquiry", "lead_id": lead["id"]}
    r = requests.post(BASE + "/api/inquiries", headers=H, json=inq_payload, timeout=10)
    check("create inquiry", r.status_code == 200 and r.json()["customer_name"] == "集成测试询盘客户", r.text[:200])
    inq = r.json(); created["inquiries"].append(inq["id"])
    r = requests.get(BASE + "/api/inquiries", headers=H, params={"status": "new", "q": "集成测试"}, timeout=10)
    check("list inquiries", r.status_code == 200 and any(x["id"] == inq["id"] for x in r.json()))
    r = requests.patch(BASE + f"/api/inquiries/{inq['id']}", headers=H, json=dict(inq_payload, status="quoted"), timeout=10)
    check("update inquiry", r.status_code == 200 and r.json()["status"] == "quoted", r.text[:200])

    # ---- assets ----
    png = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAusB9Y9Vn1cAAAAASUVORK5CYII=")
    r = requests.post(BASE + "/api/assets", headers=H,
                      files={"file": ("测试图片.png", png, "image/png")},
                      data={"title": "集成测试图片", "category": "产品图", "notes": "test asset"}, timeout=20)
    check("upload png asset", r.status_code == 200 and r.json()["file_size"] == len(png), r.text[:200])
    asset = r.json(); created["assets"].append(asset["id"])
    r = requests.get(BASE + "/api/assets", headers=H, params={"category": "产品图"}, timeout=10)
    check("list assets", r.status_code == 200 and any(x["id"] == asset["id"] for x in r.json()))
    r = requests.get(BASE + f"/api/assets/{asset['id']}/download", headers=H, timeout=10)
    check("download asset content", r.status_code == 200 and r.content == png and "image/png" in r.headers.get("content-type", ""), r.headers.get("content-type"))
    r = requests.patch(BASE + f"/api/assets/{asset['id']}", headers=H, json={"title": "集成测试图片-改名", "category": "公司资料"}, timeout=10)
    check("patch asset metadata", r.status_code == 200 and r.json()["category"] == "公司资料", r.text[:200])
    r = requests.post(BASE + "/api/assets", headers=H, files={"file": ("bad.exe", b"MZ", "application/octet-stream")}, data={"category": "其他"}, timeout=10)
    check("reject unsupported asset extension", r.status_code == 400, r.status_code)

    # ---- price list: CSV ----
    csv_text = "型号,产品名称,规格,单位,单价,币种,起订量,备注\nLX-001,嵌入式射灯,7W 3000K,件,12.50,USD,50,铝材\nLX-002,磁吸轨道灯,48V 12W,件,28,USD,20,\n"
    r = requests.post(BASE + "/api/price-lists", headers=H,
                      files={"file": ("测试报价表.csv", csv_text.encode("utf-8-sig"), "text/csv")},
                      data={"name": "集成测试报价表CSV", "currency": "USD", "notes": "csv test"}, timeout=20)
    check("upload CSV price list", r.status_code == 200 and r.json()["parse_status"] == "parsed" and len(r.json()["items"]) == 2, r.text[:300])
    pl_csv = r.json(); created["price_lists"].append(pl_csv["id"]); created["assets"].append(pl_csv["source_asset_id"])
    item0 = pl_csv["items"][0]
    check("CSV prices parsed", float(item0["price"]) == 12.5 and item0["sku"] == "LX-001" and item0["unit"] == "件", item0)
    check("CSV row_count", pl_csv["row_count"] == 2, pl_csv["row_count"])
    r = requests.get(BASE + "/api/price-lists", headers=H, timeout=10)
    check("list price lists", r.status_code == 200 and any(x["id"] == pl_csv["id"] for x in r.json()))
    r = requests.post(BASE + f"/api/price-lists/{pl_csv['id']}/items", headers=H,
                      json={"sku": "MANUAL-1", "name": "手动添加产品", "unit": "件", "price": 9.9, "moq": "10"}, timeout=10)
    check("manual add price item", r.status_code == 200 and r.json()["sku"] == "MANUAL-1", r.text[:200])
    manual_item = r.json()
    r = requests.delete(BASE + f"/api/price-items/{manual_item['id']}", headers=H, timeout=10)
    check("delete manual price item", r.status_code == 200, r.text[:200])

    # ---- price list: XLSX (two sheets) ----
    from openpyxl import Workbook
    wb = Workbook()
    ws0 = wb.active; ws0.title = "封面"; ws0["A1"] = "2026 Price List"
    ws1 = wb.create_sheet("价格表")
    ws1.append(["Item No", "Product Name", "Specification", "Unit", "Unit Price", "MOQ"])
    ws1.append(["XL-100", "Wall Lamp", "12W 2700K", "pcs", 35.5, 30])
    ws1.append(["XL-200", "Floor Lamp", "18W dimmable", "pcs", 88, 10])
    bio = io.BytesIO(); wb.save(bio)
    r = requests.post(BASE + "/api/price-lists", headers=H,
                      files={"file": ("price-list.xlsx", bio.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
                      data={"name": "集成测试报价表XLSX", "currency": "USD"}, timeout=20)
    check("upload XLSX price list (multi-sheet)", r.status_code == 200 and r.json()["parse_status"] == "parsed" and len(r.json()["items"]) == 2, r.text[:400])
    pl_xlsx = r.json(); created["price_lists"].append(pl_xlsx["id"]); created["assets"].append(pl_xlsx["source_asset_id"])
    check("XLSX prices parsed", abs(float(pl_xlsx["items"][0]["price"]) - 35.5) < 0.001 and pl_xlsx["items"][0]["name"] == "Wall Lamp", pl_xlsx["items"][0])
    r = requests.get(BASE + f"/api/price-lists/{pl_xlsx['id']}", headers=H, timeout=10)
    check("get price list detail", r.status_code == 200 and len(r.json()["items"]) == 2)

    # ---- price list: PDF file only ----
    pdf = b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\ntrailer\n<<>>\n%%EOF\n"
    r = requests.post(BASE + "/api/price-lists", headers=H,
                      files={"file": ("price-list.pdf", pdf, "application/pdf")},
                      data={"name": "集成测试报价表PDF", "currency": "EUR"}, timeout=20)
    check("upload PDF price list stored only", r.status_code == 200 and r.json()["parse_status"] == "file_only" and len(r.json()["items"]) == 0, r.text[:300])
    pl_pdf = r.json(); created["price_lists"].append(pl_pdf["id"]); created["assets"].append(pl_pdf["source_asset_id"])

    # ---- protect asset referenced by price list ----
    r = requests.delete(BASE + f"/api/assets/{pl_csv['source_asset_id']}", headers=H, timeout=10)
    check("cannot delete asset used by price list", r.status_code == 409, r.status_code)

    # ---- quotes ----
    quote_payload = {"lead_id": lead["id"], "currency": "USD", "valid_until": "2027-01-15", "notes": "test quote",
                     "items": [
                         {"price_item_id": pl_csv["items"][0]["id"], "sku": "LX-001", "name": "嵌入式射灯", "description": "7W 3000K", "unit": "件", "qty": 10, "unit_price": 12.5, "notes": "A"},
                         {"sku": "CUSTOM", "name": "定制产品", "unit": "件", "qty": 2, "unit_price": 100, "notes": "B"},
                     ]}
    r = requests.post(BASE + "/api/quotes", headers=H, json=quote_payload, timeout=10)
    check("create quote", r.status_code == 200 and float(r.json()["total"]) == 325.0 and len(r.json()["items"]) == 2, r.text[:400])
    quote = r.json(); created["quotes"].append(quote["id"])
    check("quote customer from lead", quote["customer_name"] == "集成测试客户" and quote["quote_no"].startswith("ZG-"), quote["quote_no"])
    r = requests.get(BASE + "/api/quotes", headers=H, params={"q": "集成测试"}, timeout=10)
    check("list quotes", r.status_code == 200 and any(x["id"] == quote["id"] for x in r.json()))
    r = requests.patch(BASE + f"/api/quotes/{quote['id']}", headers=H, json={"status": "sent"}, timeout=10)
    check("update quote status", r.status_code == 200 and r.json()["status"] == "sent", r.text[:200])
    r = requests.get(BASE + f"/api/quotes/{quote['id']}/export.csv", headers=H, timeout=10)
    check("export quote csv", r.status_code == 200 and "嵌入式射灯" in r.content.decode("utf-8-sig") and "合计" in r.content.decode("utf-8-sig"), r.status_code)

    # ---- marketing ----
    mk_payload = {"title": "集成测试营销计划", "channel": "Instagram", "content": "test content", "asset_id": asset["id"],
                  "planned_date": "2027-01-05", "status": "planned", "notes": "test"}
    r = requests.post(BASE + "/api/marketing", headers=H, json=mk_payload, timeout=10)
    check("create marketing", r.status_code == 200 and r.json()["title"] == "集成测试营销计划", r.text[:200])
    mk = r.json(); created["marketing"].append(mk["id"])
    r = requests.get(BASE + "/api/marketing", headers=H, timeout=10)
    check("list marketing", r.status_code == 200 and any(x["id"] == mk["id"] and x["asset_title"] for x in r.json()))
    r = requests.patch(BASE + f"/api/marketing/{mk['id']}", headers=H, json=dict(mk_payload, status="published"), timeout=10)
    check("update marketing", r.status_code == 200 and r.json()["status"] == "published", r.text[:200])

    # ---- analytics ----
    r = requests.get(BASE + "/api/analytics", headers=H, timeout=10)
    an = r.json()
    check("analytics has real aggregates", r.status_code == 200 and an["assets_total"] >= 4 and an["price_items_total"] >= 4 and an["quotes_total"] >= 1 and an["inquiries_total"] >= 1, {k: an[k] for k in ["assets_total", "price_items_total", "quotes_total", "inquiries_total"]})
    check("analytics by category", any(x["label"] == "报价表" for x in an["assets_by_category"]), an["assets_by_category"])

    # ---- agents (existing workflow still works) ----
    r = requests.post(BASE + "/api/agents/tasks", headers=H, json={"agent_code": "research", "title": "集成测试任务"}, timeout=10)
    check("create agent task", r.status_code == 200 and r.json()["status"] == "needs_approval", r.text[:200])
    task = r.json(); created["tasks"].append(task["id"])
    r = requests.post(BASE + f"/api/agents/tasks/{task['id']}/reject", headers=H, timeout=10)
    check("reject agent task", r.status_code == 200 and r.json()["status"] == "cancelled", r.text[:200])
    r = requests.post(BASE + "/api/agents/tasks", headers=H, json={"agent_code": "research", "title": "集成测试任务2"}, timeout=10)
    task2 = r.json(); created["tasks"].append(task2["id"])
    r = requests.post(BASE + f"/api/agents/tasks/{task2['id']}/approve", headers=H, timeout=10)
    check("approve agent task", r.status_code == 200 and r.json()["status"] == "approved", r.text[:200])

    # ---- cleanup ----
    ok_cleanup = True
    for qid in created["quotes"]:
        ok_cleanup &= requests.delete(BASE + f"/api/quotes/{qid}", headers=H, timeout=10).status_code == 200
    for mid in created["marketing"]:
        ok_cleanup &= requests.delete(BASE + f"/api/marketing/{mid}", headers=H, timeout=10).status_code == 200
    for iid in created["inquiries"]:
        ok_cleanup &= requests.delete(BASE + f"/api/inquiries/{iid}", headers=H, timeout=10).status_code == 200
    for pid in created["price_lists"]:
        ok_cleanup &= requests.delete(BASE + f"/api/price-lists/{pid}", headers=H, timeout=10).status_code == 200
    for aid in created["assets"]:
        r = requests.delete(BASE + f"/api/assets/{aid}", headers=H, timeout=10)
        if r.status_code not in (200, 404):
            ok_cleanup = False
    for lid in created["leads"]:
        ok_cleanup &= requests.delete(BASE + f"/api/leads/{lid}", headers=H, timeout=10).status_code == 200
    check("cleanup test records", ok_cleanup)

    r = requests.get(BASE + "/api/leads", headers=H, timeout=10)
    expected = demo_count if not EXPECT_DEMO else max(2, demo_count)
    if EXPECT_DEMO:
        check("demo leads remain", r.status_code == 200 and len(r.json()) == expected, len(r.json()) if r.status_code == 200 else r.status_code)
    print("DASH BEFORE:", dash0)
    print(f"ALL {len(results)} CHECKS PASSED")
finally:
    print("created ids:", json.dumps(created, ensure_ascii=False))
