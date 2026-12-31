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
