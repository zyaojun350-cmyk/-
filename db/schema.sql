CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE TABLE IF NOT EXISTS leads (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 company_name TEXT NOT NULL,
 contact_name TEXT,
 email TEXT,
 whatsapp TEXT,
 country TEXT,
 customer_type TEXT DEFAULT '待分类',
 source TEXT DEFAULT '手动录入',
 interest TEXT,
 stage TEXT NOT NULL DEFAULT 'new',
 owner_name TEXT,
 next_follow_up_at TIMESTAMPTZ,
 notes TEXT,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_leads_stage ON leads(stage);
CREATE INDEX IF NOT EXISTS idx_leads_country ON leads(country);
CREATE TABLE IF NOT EXISTS activities (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 lead_id UUID NOT NULL REFERENCES leads(id) ON DELETE CASCADE,
 activity_type TEXT NOT NULL DEFAULT 'note',
 summary TEXT NOT NULL,
 due_at TIMESTAMPTZ,
 completed_at TIMESTAMPTZ,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS agent_tasks (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 agent_code TEXT NOT NULL,
 task_type TEXT NOT NULL,
 title TEXT NOT NULL,
 input JSONB NOT NULL DEFAULT '{}'::jsonb,
 result JSONB,
 status TEXT NOT NULL DEFAULT 'queued',
 requires_approval BOOLEAN NOT NULL DEFAULT true,
 approval_note TEXT,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS quotes (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 lead_id UUID REFERENCES leads(id),
 quote_no TEXT UNIQUE NOT NULL,
 currency CHAR(3) NOT NULL DEFAULT 'EUR',
 status TEXT NOT NULL DEFAULT 'draft',
 total NUMERIC(14,2) NOT NULL DEFAULT 0,
 notes TEXT,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS assets (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 title TEXT NOT NULL,
 file_name TEXT,
 media_type TEXT,
 style TEXT,
 room_type TEXT,
 market_tags TEXT[] NOT NULL DEFAULT '{}',
 notes TEXT,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS audit_logs (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 actor TEXT NOT NULL DEFAULT 'system',
 action TEXT NOT NULL,
 entity_type TEXT NOT NULL,
 entity_id UUID,
 details JSONB NOT NULL DEFAULT '{}'::jsonb,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- V1.3: files stored in Postgres (Render free instances have ephemeral local disk)
ALTER TABLE assets ADD COLUMN IF NOT EXISTS category TEXT NOT NULL DEFAULT '其他';
ALTER TABLE assets ADD COLUMN IF NOT EXISTS mime_type TEXT;
ALTER TABLE assets ADD COLUMN IF NOT EXISTS file_size BIGINT NOT NULL DEFAULT 0;
ALTER TABLE assets ADD COLUMN IF NOT EXISTS data BYTEA;
ALTER TABLE assets ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ NOT NULL DEFAULT now();
CREATE INDEX IF NOT EXISTS idx_assets_category ON assets(category);

-- V1.3: quotes extension
ALTER TABLE quotes ADD COLUMN IF NOT EXISTS customer_name TEXT;
ALTER TABLE quotes ADD COLUMN IF NOT EXISTS valid_until DATE;
ALTER TABLE quotes ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ NOT NULL DEFAULT now();

-- V1.3: price lists uploaded by the user
CREATE TABLE IF NOT EXISTS price_lists (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 name TEXT NOT NULL,
 source_asset_id UUID REFERENCES assets(id) ON DELETE SET NULL,
 original_file_name TEXT,
 currency CHAR(3) NOT NULL DEFAULT 'USD',
 parse_status TEXT NOT NULL DEFAULT 'parsed',
 parse_message TEXT,
 row_count INT NOT NULL DEFAULT 0,
 notes TEXT,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS price_items (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 price_list_id UUID NOT NULL REFERENCES price_lists(id) ON DELETE CASCADE,
 sku TEXT,
 name TEXT NOT NULL,
 description TEXT,
 unit TEXT,
 price NUMERIC(14,2),
 currency CHAR(3),
 moq TEXT,
 notes TEXT,
 raw JSONB NOT NULL DEFAULT '{}'::jsonb,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
ALTER TABLE price_items ADD COLUMN IF NOT EXISTS sort_order INT NOT NULL DEFAULT 0;
CREATE INDEX IF NOT EXISTS idx_price_items_list ON price_items(price_list_id);
CREATE INDEX IF NOT EXISTS idx_price_items_name ON price_items(name);
CREATE TABLE IF NOT EXISTS quote_items (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 quote_id UUID NOT NULL REFERENCES quotes(id) ON DELETE CASCADE,
 price_item_id UUID REFERENCES price_items(id) ON DELETE SET NULL,
 sku TEXT,
 name TEXT NOT NULL,
 description TEXT,
 unit TEXT,
 qty NUMERIC(14,2) NOT NULL DEFAULT 1,
 unit_price NUMERIC(14,2) NOT NULL DEFAULT 0,
 amount NUMERIC(16,2) NOT NULL DEFAULT 0,
 notes TEXT,
 sort_order INT NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_quote_items_quote ON quote_items(quote_id);
CREATE INDEX IF NOT EXISTS idx_quotes_created ON quotes(created_at);

-- V1.3: inquiries
CREATE TABLE IF NOT EXISTS inquiries (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 lead_id UUID REFERENCES leads(id) ON DELETE SET NULL,
 customer_name TEXT NOT NULL,
 contact_name TEXT,
 email TEXT,
 whatsapp TEXT,
 country TEXT,
 product_interest TEXT,
 quantity TEXT,
 target_price TEXT,
 source TEXT DEFAULT '手动录入',
 status TEXT NOT NULL DEFAULT 'new',
 priority TEXT NOT NULL DEFAULT 'normal',
 notes TEXT,
 next_follow_up_at TIMESTAMPTZ,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_inquiries_status ON inquiries(status);
CREATE INDEX IF NOT EXISTS idx_inquiries_created ON inquiries(created_at);

-- V1.3: marketing content plans
CREATE TABLE IF NOT EXISTS marketing_items (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 title TEXT NOT NULL,
 channel TEXT NOT NULL DEFAULT 'Instagram',
 content TEXT,
 asset_id UUID REFERENCES assets(id) ON DELETE SET NULL,
 planned_date DATE,
 status TEXT NOT NULL DEFAULT 'planned',
 notes TEXT,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_marketing_status ON marketing_items(status);
