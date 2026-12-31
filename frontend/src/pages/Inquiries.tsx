import { useEffect, useState } from 'react'
import { Pencil, Plus, Search, Trash2 } from 'lucide-react'
import { INQUIRY_PRIORITY_NAMES, INQUIRY_STATUS_NAMES, SOURCES, apiJson, fmtDateTime, type Inquiry, type Lead } from '../api'
import { ErrorAlert, Loading, Modal, ModalError, Pill, useApiData } from '../ui'

type InquiryForm = {
  customer_name: string; contact_name: string; country: string; email: string; whatsapp: string; product_interest: string
  quantity: string; target_price: string; source: string; status: string; priority: string; next_follow_up_at: string; notes: string; lead_id: string
}
const emptyForm = (): InquiryForm => ({
  customer_name: '', contact_name: '', country: '', email: '', whatsapp: '', product_interest: '', quantity: '', target_price: '',
  source: '手动录入', status: 'new', priority: 'normal', next_follow_up_at: '', notes: '', lead_id: '',
})
const fromInquiry = (i: Inquiry): InquiryForm => ({
  customer_name: i.customer_name || '', contact_name: i.contact_name || '', country: i.country || '', email: i.email || '',
  whatsapp: i.whatsapp || '', product_interest: i.product_interest || '', quantity: i.quantity || '', target_price: i.target_price || '',
  source: i.source || '手动录入', status: i.status || 'new', priority: i.priority || 'normal',
  next_follow_up_at: (i.next_follow_up_at || '').slice(0, 10), notes: i.notes || '', lead_id: i.lead_id || '',
})

const statusTone = (s: string): 'blue' | 'amber' | 'green' | 'red' | 'gray' => {
  if (s === 'new') return 'blue'
  if (s === 'following' || s === 'quoted') return 'amber'
  if (s === 'won') return 'green'
  if (s === 'lost') return 'red'
  return 'gray'
}
const priorityTone = (p: string): 'red' | 'gray' | 'amber' => p === 'high' ? 'red' : p === 'low' ? 'gray' : 'amber'

export default function InquiriesPage() {
  const [query, setQuery] = useState('')
  const [debounced, setDebounced] = useState('')
  const [status, setStatus] = useState('')
  const [showForm, setShowForm] = useState(false)
  const [editing, setEditing] = useState<Inquiry | null>(null)
  const [form, setForm] = useState<InquiryForm>(emptyForm())
  const [formError, setFormError] = useState('')
  const [saving, setSaving] = useState(false)

  useEffect(() => { const timer = setTimeout(() => setDebounced(query), 250); return () => clearTimeout(timer) }, [query])
  const path = `/api/inquiries?q=${encodeURIComponent(debounced)}${status ? `&status=${status}` : ''}`
  const { data, loading, error, setError, reload } = useApiData<Inquiry[]>(path)
  const { data: leadsData } = useApiData<Lead[]>('/api/leads')
  const inquiries = data || []
  const leads = leadsData || []

  function openAdd() { setEditing(null); setForm(emptyForm()); setFormError(''); setShowForm(true) }
  function openEdit(i: Inquiry) { setEditing(i); setForm(fromInquiry(i)); setFormError(''); setShowForm(true) }

  function chooseLead(leadId: string) {
    const lead = leads.find(l => l.id === leadId)
    setForm(prev => ({
      ...prev, lead_id: leadId,
      customer_name: prev.customer_name || lead?.company_name || '',
      contact_name: prev.contact_name || lead?.contact_name || '',
      country: prev.country || lead?.country || '',
      email: prev.email || lead?.email || '',
      whatsapp: prev.whatsapp || lead?.whatsapp || '',
    }))
  }

  async function submit(e: React.FormEvent) {
    e.preventDefault()
    setSaving(true); setFormError('')
    try {
      const payload = { ...form, lead_id: form.lead_id || null, next_follow_up_at: form.next_follow_up_at || null }
      if (editing) await apiJson(`/api/inquiries/${editing.id}`, { method: 'PATCH', body: payload })
      else await apiJson('/api/inquiries', { method: 'POST', body: payload })
      setShowForm(false); setEditing(null); reload()
    } catch (err: any) { setFormError(err?.message || '保存询盘失败') } finally { setSaving(false) }
  }

  async function remove(i: Inquiry) {
    if (!window.confirm(`确定删除询盘「${i.customer_name}」吗？`)) return
    setError('')
    try { await apiJson(`/api/inquiries/${i.id}`, { method: 'DELETE' }); reload() }
    catch (err: any) { setError('删除询盘失败：' + (err?.message || '')) }
  }

  return (
    <>
      <div className="pagehead">
        <div>
          <div className="eyebrow">INQUIRY PIPELINE</div>
          <h1>询盘管理</h1>
          <p>统一记录客户需求、来源渠道、优先级和跟进状态。</p>
        </div>
        <button className="primary" onClick={openAdd}><Plus size={17} /> 新增询盘</button>
      </div>
      <div className="toolbar">
        <div className="btnrow">
          <div className="search"><Search size={17} /><input placeholder="搜索客户、国家或需求产品..." value={query} onChange={e => setQuery(e.target.value)} /></div>
          <select className="filter-select" value={status} onChange={e => setStatus(e.target.value)}>
            <option value="">全部状态</option>
            {Object.entries(INQUIRY_STATUS_NAMES).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select>
        </div>
        <span>{inquiries.length} 条询盘</span>
      </div>
      <ErrorAlert error={error} onClose={() => setError('')} />
      {loading && !data ? <Loading /> : (
        <section className="panel">
          <div className="tablewrap">
            <table>
              <thead><tr><th>客户 / 联系人</th><th>国家</th><th>需求产品</th><th>数量 / 目标价</th><th>来源</th><th>状态</th><th>优先级</th><th>下次跟进</th><th>操作</th></tr></thead>
              <tbody>
                {inquiries.map(i => (
                  <tr key={i.id}>
                    <td><b>{i.customer_name}</b><small>{i.contact_name || '未填写联系人'}{i.lead_company ? ` · 客户：${i.lead_company}` : ''}</small></td>
                    <td>{i.country || '—'}</td>
                    <td>{i.product_interest || '—'}</td>
                    <td>{i.quantity || '—'}<small>{i.target_price ? `目标价 ${i.target_price}` : ''}</small></td>
                    <td>{i.source || '—'}</td>
                    <td><Pill tone={statusTone(i.status)}>{INQUIRY_STATUS_NAMES[i.status] || i.status}</Pill></td>
                    <td><Pill tone={priorityTone(i.priority)}>{INQUIRY_PRIORITY_NAMES[i.priority] || i.priority}</Pill></td>
                    <td>{i.next_follow_up_at ? fmtDateTime(i.next_follow_up_at).slice(0, 10) : '—'}</td>
                    <td>
                      <div className="actioncell">
                        <button className="rowbtn" onClick={() => openEdit(i)}><Pencil size={12} /> 编辑</button>
                        <button className="rowbtn danger" onClick={() => remove(i)}><Trash2 size={12} /> 删除</button>
                      </div>
                    </td>
                  </tr>
                ))}
                {inquiries.length === 0 && <tr><td colSpan={9} className="empty">暂无询盘记录</td></tr>}
              </tbody>
            </table>
          </div>
        </section>
      )}
      {showForm && (
        <Modal title={editing ? '编辑询盘' : '新增询盘'} subtitle="记录客户需求后，可继续转成客户或报价单" onClose={() => setShowForm(false)} wide>
          <form onSubmit={submit}>
            <ModalError error={formError} />
            <div className="formgrid">
              <label>关联客户（可选）
                <select value={form.lead_id} onChange={e => chooseLead(e.target.value)}>
                  <option value="">不关联 / 新客户</option>
                  {leads.map(l => <option key={l.id} value={l.id}>{l.company_name}{l.contact_name ? `（${l.contact_name}）` : ''}</option>)}
                </select>
              </label>
              <label>客户名称 *<input required value={form.customer_name} onChange={e => setForm({ ...form, customer_name: e.target.value })} /></label>
              <label>联系人<input value={form.contact_name} onChange={e => setForm({ ...form, contact_name: e.target.value })} /></label>
              <label>国家/地区<input value={form.country} onChange={e => setForm({ ...form, country: e.target.value })} /></label>
              <label>邮箱<input type="email" value={form.email} onChange={e => setForm({ ...form, email: e.target.value })} /></label>
              <label>WhatsApp<input value={form.whatsapp} onChange={e => setForm({ ...form, whatsapp: e.target.value })} /></label>
              <label>需求产品<input placeholder="例如：磁吸轨道灯、别墅照明方案" value={form.product_interest} onChange={e => setForm({ ...form, product_interest: e.target.value })} /></label>
              <label>数量<input placeholder="例如：200 pcs / 3 套" value={form.quantity} onChange={e => setForm({ ...form, quantity: e.target.value })} /></label>
              <label>目标价<input placeholder="例如：USD 20 / 套" value={form.target_price} onChange={e => setForm({ ...form, target_price: e.target.value })} /></label>
              <label>来源
                <select value={form.source} onChange={e => setForm({ ...form, source: e.target.value })}>
                  {SOURCES.map(s => <option key={s}>{s}</option>)}
                </select>
              </label>
              <label>状态
                <select value={form.status} onChange={e => setForm({ ...form, status: e.target.value })}>
                  {Object.entries(INQUIRY_STATUS_NAMES).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
                </select>
              </label>
              <label>优先级
                <select value={form.priority} onChange={e => setForm({ ...form, priority: e.target.value })}>
                  {Object.entries(INQUIRY_PRIORITY_NAMES).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
                </select>
              </label>
              <label>下次跟进日期<input type="date" value={form.next_follow_up_at} onChange={e => setForm({ ...form, next_follow_up_at: e.target.value })} /></label>
              <label className="full">备注<textarea rows={3} value={form.notes} onChange={e => setForm({ ...form, notes: e.target.value })} /></label>
            </div>
            <div className="modalactions">
              <button type="button" className="secondary" onClick={() => setShowForm(false)}>取消</button>
              <button className="primary" disabled={saving}>{saving ? '保存中…' : '保存询盘'}</button>
            </div>
          </form>
        </Modal>
      )}
    </>
  )
}
