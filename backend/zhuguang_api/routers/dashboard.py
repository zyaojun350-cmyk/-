from fastapi import APIRouter

from ..db import db

router = APIRouter()


@router.get("/dashboard")
def dashboard():
    with db() as conn:
        stages = conn.execute("SELECT stage, count(*) AS total FROM leads GROUP BY stage ORDER BY stage").fetchall()
        total = conn.execute("SELECT count(*) AS n FROM leads").fetchone()["n"]
        pending = conn.execute("SELECT count(*) AS n FROM agent_tasks WHERE status='needs_approval'").fetchone()["n"]
        followups = conn.execute("SELECT count(*) AS n FROM leads WHERE next_follow_up_at IS NOT NULL AND next_follow_up_at <= now()").fetchone()["n"]
        tasks = conn.execute("SELECT count(*) AS n FROM agent_tasks").fetchone()["n"]
        inquiries_total = conn.execute("SELECT count(*) AS n FROM inquiries").fetchone()["n"]
        quotes_total = conn.execute("SELECT count(*) AS n FROM quotes").fetchone()["n"]
        assets_total = conn.execute("SELECT count(*) AS n FROM assets WHERE data IS NOT NULL").fetchone()["n"]
        asset_bytes = conn.execute("SELECT COALESCE(sum(file_size),0)::bigint AS n FROM assets WHERE data IS NOT NULL").fetchone()["n"]
        price_lists_total = conn.execute("SELECT count(*) AS n FROM price_lists").fetchone()["n"]
        price_items_total = conn.execute("SELECT count(*) AS n FROM price_items").fetchone()["n"]
        recent_leads = conn.execute("SELECT * FROM leads ORDER BY updated_at DESC LIMIT 5").fetchall()
        recent_assets = conn.execute(
            "SELECT id,title,category,file_size,created_at FROM assets WHERE data IS NOT NULL ORDER BY created_at DESC LIMIT 5"
        ).fetchall()
    return {
        "total_leads": total, "lead_stages": stages, "pending_approvals": pending, "due_followups": followups,
        "agent_tasks": tasks, "inquiries_total": inquiries_total, "quotes_total": quotes_total,
        "assets_total": assets_total, "asset_bytes": asset_bytes, "price_lists_total": price_lists_total,
        "price_items_total": price_items_total, "recent_leads": recent_leads, "recent_assets": recent_assets,
    }


@router.get("/analytics")
def analytics():
    with db() as conn:
        leads_total = conn.execute("SELECT count(*) AS n FROM leads").fetchone()["n"]
        leads_by_stage = conn.execute("SELECT stage AS label, count(*)::int AS total FROM leads GROUP BY stage ORDER BY total DESC").fetchall()
        leads_by_country = conn.execute(
            "SELECT COALESCE(NULLIF(trim(country),''),'未填写') AS label, count(*)::int AS total FROM leads GROUP BY 1 ORDER BY total DESC LIMIT 10"
        ).fetchall()
        inquiries_total = conn.execute("SELECT count(*) AS n FROM inquiries").fetchone()["n"]
        inquiries_by_status = conn.execute("SELECT status AS label, count(*)::int AS total FROM inquiries GROUP BY status ORDER BY total DESC").fetchall()
        quotes_total = conn.execute("SELECT count(*) AS n FROM quotes").fetchone()["n"]
        quotes_by_status = conn.execute("SELECT status AS label, count(*)::int AS total FROM quotes GROUP BY status ORDER BY total DESC").fetchall()
        quotes_by_currency = conn.execute(
            "SELECT currency AS label, count(*)::int AS count, COALESCE(sum(total),0)::float AS total FROM quotes GROUP BY currency ORDER BY currency"
        ).fetchall()
        price_lists_total = conn.execute("SELECT count(*) AS n FROM price_lists").fetchone()["n"]
        price_items_total = conn.execute("SELECT count(*) AS n FROM price_items").fetchone()["n"]
        assets_total = conn.execute("SELECT count(*) AS n FROM assets WHERE data IS NOT NULL").fetchone()["n"]
        asset_bytes = conn.execute("SELECT COALESCE(sum(file_size),0)::bigint AS n FROM assets WHERE data IS NOT NULL").fetchone()["n"]
        assets_by_category = conn.execute(
            "SELECT category AS label, count(*)::int AS total, COALESCE(sum(file_size),0)::bigint AS bytes FROM assets WHERE data IS NOT NULL GROUP BY category ORDER BY total DESC"
        ).fetchall()
        marketing_total = conn.execute("SELECT count(*) AS n FROM marketing_items").fetchone()["n"]
        marketing_by_status = conn.execute("SELECT status AS label, count(*)::int AS total FROM marketing_items GROUP BY status ORDER BY total DESC").fetchall()
        sources = conn.execute("""SELECT COALESCE(NULLIF(trim(source),''),'未填写') AS source,
            count(*)::int AS total, count(*) FILTER (WHERE status='won')::int AS won,
            round(100.0*count(*) FILTER (WHERE status='won')/count(*),2)::float AS rate
            FROM inquiries GROUP BY 1 ORDER BY 2 DESC,1""").fetchall()
        agents_by_status = conn.execute("SELECT status AS label, count(*)::int AS total FROM agent_tasks GROUP BY status ORDER BY total DESC").fetchall()
    return {
        "leads_total": leads_total, "leads_by_stage": leads_by_stage, "leads_by_country": leads_by_country,
        "inquiries_total": inquiries_total, "inquiries_by_status": inquiries_by_status,
        "quotes_total": quotes_total, "quotes_by_status": quotes_by_status, "quotes_by_currency": quotes_by_currency,
        "price_lists_total": price_lists_total, "price_items_total": price_items_total,
        "assets_total": assets_total, "asset_bytes": asset_bytes, "assets_by_category": assets_by_category,
        "marketing_total": marketing_total, "marketing_by_status": marketing_by_status,
        "sources": sources, "agents_by_status": agents_by_status,
    }
