// 统一 API 客户端、类型、业务字典与格式化工具
export const API = (import.meta.env.VITE_API_BASE || 'http://localhost:8000').replace(/\/$/, '')
const TOKEN_KEY = 'zhuguang_token'
export const UNAUTHORIZED_EVENT = 'zhuguang-unauthorized'

export function getToken(): string {
  try { return localStorage.getItem(TOKEN_KEY) || '' } catch { return '' }
}
export function setToken(token: string) {
  try { localStorage.setItem(TOKEN_KEY, token) } catch {}
}
export function clearToken() {
  try { localStorage.removeItem(TOKEN_KEY) } catch {}
}

export class ApiError extends Error {
  status: number
  constructor(status: number, message: string) { super(message); this.status = status }
}

function authHeaders(): Record<string, string> {
  const token = getToken()
  return token ? { Authorization: `Bearer ${token}` } : {}
}

function handleUnauthorized() {
  clearToken()
  window.dispatchEvent(new Event(UNAUTHORIZED_EVENT))
}

async function errorMessage(r: Response): Promise<string> {
  try {
    const data = await r.json()
    const detail = data?.detail ?? data?.message
    if (typeof detail === 'string') return detail
    if (detail) return JSON.stringify(detail)
  } catch {}
  return `请求失败（HTTP ${r.status}）`
}

export async function apiJson<T = any>(path: string, options: { method?: string; body?: any; headers?: Record<string, string> } = {}): Promise<T> {
  const headers: Record<string, string> = { ...authHeaders(), ...(options.headers || {}) }
  let body: BodyInit | undefined
  if (options.body instanceof FormData) {
    body = options.body
  } else if (options.body !== undefined) {
    headers['Content-Type'] = 'application/json'
    body = JSON.stringify(options.body)
  }
  const res = await fetch(API + path, { method: options.method || 'GET', headers, body })
  if (res.status === 401 && path !== '/api/auth/login') {
    handleUnauthorized()
    throw new ApiError(401, '登录已过期，请重新登录')
  }
  if (!res.ok) throw new ApiError(res.status, await errorMessage(res))
  const type = res.headers.get('content-type') || ''
  if (type.includes('application/json')) return await res.json() as T
  return await res.text() as unknown as T
}

export async function apiBlob(path: string): Promise<Blob> {
  const res = await fetch(API + path, { headers: authHeaders() })
  if (res.status === 401) { handleUnauthorized(); throw new ApiError(401, '登录已过期，请重新登录') }
  if (!res.ok) throw new ApiError(res.status, await errorMessage(res))
  return await res.blob()
}

export async function apiDownload(path: string, filename: string) {
  const blob = await apiBlob(path)
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename || 'download'
  document.body.appendChild(a)
  a.click()
  a.remove()
  setTimeout(() => URL.revokeObjectURL(url), 1500)
}

// ----------------------------- Types -----------------------------
export type Lead = {
  id: string; company_name: string; contact_name?: string | null; email?: string | null; whatsapp?: string | null
  country?: string | null; customer_type?: string | null; source?: string | null; interest?: string | null
  stage: string; owner_name?: string | null; next_follow_up_at?: string | null; notes?: string | null
  created_at?: string; updated_at?: string
}
export type Task = { input?: Quote; result?: {receipt?: string}; id: string; agent_code: string; title: string; task_type: string; status: string; created_at: string; approval_note?: string | null }
export type Activity = { id: string; lead_id: string; activity_type: string; summary: string; created_at: string }
export type Inquiry = {
  id: string; lead_id?: string | null; customer_name: string; contact_name?: string | null; email?: string | null
  whatsapp?: string | null; country?: string | null; product_interest?: string | null; quantity?: string | null
  target_price?: string | null; source?: string | null; status: string; priority: string; notes?: string | null
  next_follow_up_at?: string | null; created_at?: string; updated_at?: string; lead_company?: string | null
}
export type Asset = {
  id: string; title: string; file_name?: string | null; category: string; mime_type?: string | null
  media_type?: string | null; file_size: number; notes?: string | null; created_at?: string; updated_at?: string
}
export type PriceItem = {
  id: string; price_list_id?: string; sort_order?: number; sku?: string | null; name: string
  description?: string | null; unit?: string | null; price?: number | string | null; currency?: string | null
  moq?: string | null; notes?: string | null; created_at?: string
}
export type PriceList = {
  id: string; name: string; source_asset_id?: string | null; original_file_name?: string | null; currency: string
  parse_status: string; parse_message?: string | null; row_count: number; notes?: string | null; created_at?: string
  item_count?: number; items?: PriceItem[]
}
export type QuoteItem = {
  id?: string; price_item_id?: string | null; sku?: string | null; name: string; description?: string | null
  unit?: string | null; qty: number | string; unit_price: number | string; amount?: number | string | null; notes?: string | null
}
export type Quote = {
  id: string; lead_id?: string | null; customer_name?: string | null; quote_no: string; currency: string; status: string
  total: number | string; notes?: string | null; valid_until?: string | null; created_at?: string; updated_at?: string
  lead_company?: string | null; item_count?: number; items?: QuoteItem[]
}
export type MarketingItem = {
  id: string; title: string; channel: string; content?: string | null; asset_id?: string | null
  planned_date?: string | null; status: string; notes?: string | null; created_at?: string; updated_at?: string
  asset_title?: string | null
}
export type NameCount = { label: string; total: number }
export type DashboardData = {
  total_leads: number; lead_stages: { stage: string; total: number }[]; pending_approvals: number; due_followups: number
  agent_tasks: number; inquiries_total: number; quotes_total: number; assets_total: number; asset_bytes: number
  price_lists_total: number; price_items_total: number; recent_leads: Lead[]
  recent_assets: { id: string; title: string; category: string; file_size: number; created_at: string }[]
}
export type AnalyticsData = { sources: {source:string; total:number; won:number; rate:number}[];
  leads_total: number; leads_by_stage: NameCount[]; leads_by_country: NameCount[]
  inquiries_total: number; inquiries_by_status: NameCount[]
  quotes_total: number; quotes_by_status: NameCount[]; quotes_by_currency: { label: string; count: number; total: number }[]
  price_lists_total: number; price_items_total: number; assets_total: number; asset_bytes: number
  assets_by_category: { label: string; total: number; bytes: number }[]
  marketing_total: number; marketing_by_status: NameCount[]; agents_by_status: NameCount[]
}

// ----------------------------- Labels -----------------------------
export const STAGE_NAMES: Record<string, string> = { new: '新线索', qualified: '有效客户', needs_confirmed: '需求确认', quoted: '已报价', negotiation: '谈判中', won: '已成交', lost: '已流失', paused: '暂停' }
export const CUSTOMER_TYPES = ['灯光设计事务所', '室内设计公司', '装修公司', '灯具批发商', '零售商', '项目业主', '待分类']
export const SOURCES = ['手动录入', '网站', 'WhatsApp', 'Email', '展会', '社媒', '转介绍', '其他']
export const ASSET_CATEGORIES = ['产品图', '产品资料', '公司资料', '认证证书', '案例图', '营销素材', '报价表', '其他']
export const UPLOAD_CATEGORIES = ASSET_CATEGORIES.filter(c => c !== '报价表')
export const CURRENCIES = ['USD', 'EUR', 'AUD', 'GBP', 'CNY']
export const INQUIRY_STATUS_NAMES: Record<string, string> = { new: '新询盘', following: '跟进中', quoted: '已报价', won: '已成交', lost: '已流失', paused: '暂停' }
export const INQUIRY_PRIORITY_NAMES: Record<string, string> = { low: '低', normal: '普通', high: '高' }
export const QUOTE_STATUS_NAMES: Record<string, string> = { draft: '草稿', sent: '已发送', accepted: '已接受', rejected: '已拒绝', expired: '已过期' }
export const MARKETING_STATUS_NAMES: Record<string, string> = { planned: '计划中', draft: '草稿', ready: '待发布', published: '已发布', cancelled: '已取消' }
export const MARKETING_CHANNELS = ['Instagram', 'Pinterest', 'LinkedIn', 'Facebook', 'TikTok', '官网', '邮件', '其他']
export const AGENT_NAMES: Record<string, string> = { research: '海外研究 Agent', acquisition: '获客 Agent', crm: 'CRM 管理 Agent', trade_ops: '外贸执行 Agent' }
export const ACTIVITY_TYPE_NAMES: Record<string, string> = { note: '备注', call: '电话', email: '邮件', whatsapp: 'WhatsApp', meeting: '会议', other: '其他' }
export const TASK_STATUS_NAMES: Record<string, string> = { simulated: '模拟已完成', revoked: '已撤销', queued: '排队中', needs_approval: '待审批', approved: '已批准', cancelled: '已拒绝', completed: '已完成' }

// ----------------------------- Format helpers -----------------------------
export function fmtMoney(value: number | string | null | undefined, currency?: string | null): string {
  const n = Number(value ?? 0)
  const text = (Number.isFinite(n) ? n : 0).toLocaleString('zh-CN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
  return currency ? `${currency} ${text}` : text
}
export function fmtNumber(value: number | string | null | undefined): string {
  const n = Number(value ?? 0)
  return Number.isFinite(n) ? n.toLocaleString('zh-CN', { maximumFractionDigits: 2 }) : '0'
}
export function fmtSize(bytes?: number | null): string {
  const n = Number(bytes || 0)
  if (n < 1024) return `${n} B`
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KB`
  if (n < 1024 * 1024 * 1024) return `${(n / 1024 / 1024).toFixed(1)} MB`
  return `${(n / 1024 / 1024 / 1024).toFixed(2)} GB`
}
export function fmtDateTime(value?: string | null): string {
  if (!value) return '—'
  const d = new Date(value)
  if (Number.isNaN(d.getTime())) return String(value)
  return d.toLocaleString('zh-CN', { hour12: false })
}
export function fmtDateOnly(value?: string | null): string {
  if (!value) return '—'
  return String(value).slice(0, 10)
}
export function isImageAsset(asset: { mime_type?: string | null; file_name?: string | null }): boolean {
  const mime = (asset.mime_type || '').toLowerCase()
  const name = (asset.file_name || '').toLowerCase()
  return mime.startsWith('image/') || /\.(png|jpe?g|webp|gif|bmp)$/.test(name)
}
export function isPdfAsset(asset: { mime_type?: string | null; file_name?: string | null }): boolean {
  const mime = (asset.mime_type || '').toLowerCase()
  const name = (asset.file_name || '').toLowerCase()
  return mime === 'application/pdf' || name.endsWith('.pdf')
}
