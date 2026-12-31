import { useEffect, useState } from 'react'
import { MessageSquarePlus, Pencil, Plus, Search, Trash2 } from 'lucide-react'
import { ACTIVITY_TYPE_NAMES, CUSTOMER_TYPES, STAGE_NAMES, apiJson, fmtDateOnly, fmtDateTime, type Activity, type Lead } from '../api'
import { ErrorAlert, Loading, Modal, ModalError, useApiData } from '../ui'

type LeadFormState = {
  company_name: string; contact_name: string; country: string; customer_type: string; email: string; whatsapp: string
  interest: string; stage: string; next_follow_up_at: string; notes: string
}

const emptyForm = (): LeadFormState => ({
  company_name: '', contact_name: '', country: '', customer_type: '灯光设计事务所', email: '', whatsapp: '',
  interest: '', stage: 'new', next_follow_up_at: '', notes: '',
})
const fromLead = (l: Lead): LeadFormState => ({
  company_name: l.company_name || '', contact_name: l.contact_name || '', country: l.country || '',
  customer_type: l.customer_type || '待分类', email: l.email || '', whatsapp: l.whatsapp || '',
  interest: l.interest || '', stage: l.stage || 'new', next_follow_up_at: (l.next_follow_up_at || '').slice(0, 10), notes: l.notes || '',
})

function FollowupModal({ lead, onClose }: { lead: Lead; onClose: () => void }) {
  const [activities, setActivities] = useState<Activity[]>([])
  const [type, setType] = useState('note')
  const [summary, setSummary] = useState('')
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    apiJson<Activity[]>(`/api/leads/${lead.id}/activities`)
      .then(setActivities).catch((e: any) => setError(e?.message || '加载跟进记录失败')).finally(() => setLoading(false))
  }, [lead.id])

  async function add(e: React.FormEvent) {
    e.preventDefault()
    if (!summary.trim()) return
    setBusy(true); setError('')
    try {
      const row = await apiJson<Activity>(`/api/leads/${lead.id}/activities`, { method: 'POST', body: { activity_type: type, summary: summary.trim() } })
      setActivities(prev => [row, ...prev]); setSummary('')
    } catch (err: any) { setError(err?.message || '保存失败') } finally { setBusy(false) }
  }

  return (
    <Modal title={`跟进记录 · ${lead.company_name}`} subtitle="记录沟通、报价、寄样等进展" onClose={onClose} wide>
      {error && <ModalError error={error} />}
      <form className="followup-form" onSubmit={add}>
        <label>类型
          <select value={type} onChange={e => setType(e.target.value)}>
            {Object.entries(ACTIVITY_TYPE_NAMES).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select>
        </label>
        <label className="grow">跟进内容
          <textarea rows={2} required placeholder="例如：已发送报价单，客户希望确认交期…" value={summary} onChange={e => setSummary(e.target.value)} />
        </label>
        <button className="primary" disabled={busy}><MessageSquarePlus size={15} /> 添加记录</button>
      </form>
      {loading ? <Loading /> : activities.length === 0 ? <div className="empty">还没有跟进记录</div> : (
        <div className="activity-list">
          {activities.map(a => (
            <div className="activity-row" key={a.id}>
              <span className="pill blue">{ACTIVITY_TYPE_NAMES[a.activity_type] || a.activity_type}</span>
              <div><b>{a.summary}</b><small>{fmtDateTime(a.created_at)}</small></div>
            </div>
          ))}
        </div>
      )}
    </Modal>
  )
}

export default function LeadsPage() {
  const [query, setQuery] = useState('')
  const [debounced, setDebounced] = useState('')
  const [stage, setStage] = useState('')
  const [showForm, setShowForm] = useState(false)
  const [editing, setEditing] = useState<Lead | null>(null)
  const [form, setForm] = useState<LeadFormState>(emptyForm())
  const [formError, setFormError] = useState('')
  const [saving, setSaving] = useState(false)
  const [followLead, setFollowLead] = useState<Lead | null>(null)

  useEffect(() => { const timer = setTimeout(() => setDebounced(query), 250); return () => clearTimeout(timer) }, [query])
  const path = `/api/leads?q=${encodeURIComponent(debounced)}${stage ? `&stage=${stage}` : ''}`
  const { data, loading, error, setError, reload } = useApiData<Lead[]>(path)
  const leads = data || []

  function openAdd() { setEditing(null); setForm(emptyForm()); setFormError(''); setShowForm(true) }
  function openEdit(l: Lead) { setEditing(l); setForm(fromLead(l)); setFormError(''); setShowForm(true) }

  async function submit(e: React.FormEvent) {
    e.preventDefault()
    setSaving(true); setFormError('')
    try {
      const payload = { ...form, expected_version: editing?.updated_at, next_follow_up_at: form.next_follow_up_at || null }
      if (editing) await apiJson(`/api/leads/${editing.id}`, { method: 'PATCH', body: payload })
      else await apiJson('/api/leads', { method: 'POST', body: payload })
      setShowForm(false); setEditing(null); reload()
    } catch (err: any) { setFormError(err?.message || '保存客户失败') } finally { setSaving(false) }
  }

  async function remove(l: Lead) {
    if (!window.confirm(`确定删除客户「${l.company_name}」吗？关联的跟进记录也会删除。`)) return
    setError('')
    try { await apiJson(`/api/leads/${l.id}`, { method: 'DELETE' }); reload() }
    catch (err: any) { setError('删除客户失败：' + (err?.message || '')) }
  }

  return (
    <>
      <div className="pagehead">
        <div>
          <div className="eyebrow">CUSTOMER RELATIONSHIP</div>
          <h1>客户 CRM</h1>
          <p>集中管理海外客户、需求、阶段和跟进记录。</p>
        </div>
        <button className="primary" onClick={openAdd}><Plus size={17} /> 新增客户</button>
      </div>
      <div className="toolbar">
        <div className="btnrow">
          <div className="search"><Search size={17} /><input placeholder="搜索公司、联系人、国家或需求..." value={query} onChange={e => setQuery(e.target.value)} /></div>
          <select className="filter-select" value={stage} onChange={e => setStage(e.target.value)}>
            <option value="">全部阶段</option>
            {Object.entries(STAGE_NAMES).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select>
        </div>
        <span>{leads.length} 位客户</span>
      </div>
      <ErrorAlert error={error} onClose={() => setError('')} />
      {loading && !data ? <Loading /> : (
        <section className="panel">
          <div className="tablewrap">
            <table>
              <thead><tr><th>公司 / 联系人</th><th>国家</th><th>客户类型</th><th>需求方向</th><th>阶段</th><th>下次跟进</th><th>操作</th></tr></thead>
              <tbody>
                {leads.map(l => (
                  <tr key={l.id}>
                    <td><b>{l.company_name}</b><small>{l.contact_name || '未填写联系人'}{l.email ? ` · ${l.email}` : ''}</small></td>
                    <td>{l.country || '—'}</td>
                    <td>{l.customer_type || '—'}</td>
                    <td>{l.interest || '—'}</td>
                    <td><span className="pill amber">{STAGE_NAMES[l.stage] || l.stage}</span></td>
                    <td>{fmtDateOnly(l.next_follow_up_at)}</td>
                    <td>
                      <div className="actioncell">
                        <button className="rowbtn" onClick={() => openEdit(l)}><Pencil size={12} /> 编辑</button>
                        <button className="rowbtn" onClick={() => setFollowLead(l)}><MessageSquarePlus size={12} /> 跟进</button>
                        <button className="rowbtn danger" onClick={() => remove(l)}><Trash2 size={12} /> 删除</button>
                      </div>
                    </td>
                  </tr>
                ))}
                {leads.length === 0 && <tr><td colSpan={7} className="empty">暂无客户记录</td></tr>}
              </tbody>
            </table>
          </div>
        </section>
      )}
      {showForm && (
        <Modal title={editing ? '编辑客户' : '新增客户'} subtitle="客户信息和跟进阶段可随时修改" onClose={() => setShowForm(false)}>
          <form onSubmit={submit}>
            <ModalError error={formError} />
            <div className="formgrid">
              <label>公司名称 *<input required value={form.company_name} onChange={e => setForm({ ...form, company_name: e.target.value })} /></label>
              <label>联系人<input value={form.contact_name} onChange={e => setForm({ ...form, contact_name: e.target.value })} /></label>
              <label>国家/地区<input placeholder="例如 Germany" value={form.country} onChange={e => setForm({ ...form, country: e.target.value })} /></label>
              <label>客户类型
                <select value={form.customer_type} onChange={e => setForm({ ...form, customer_type: e.target.value })}>
                  {CUSTOMER_TYPES.map(t => <option key={t}>{t}</option>)}
                </select>
              </label>
              <label>邮箱<input type="email" value={form.email} onChange={e => setForm({ ...form, email: e.target.value })} /></label>
              <label>WhatsApp<input value={form.whatsapp} onChange={e => setForm({ ...form, whatsapp: e.target.value })} /></label>
              <label>客户需求<input value={form.interest} onChange={e => setForm({ ...form, interest: e.target.value })} /></label>
              <label>客户阶段
                <select value={form.stage} onChange={e => setForm({ ...form, stage: e.target.value })}>
                  {Object.entries(STAGE_NAMES).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
                </select>
              </label>
              <label>下次跟进日期<input type="date" value={form.next_follow_up_at} onChange={e => setForm({ ...form, next_follow_up_at: e.target.value })} /></label>
              <label className="full">备注<textarea rows={3} value={form.notes} onChange={e => setForm({ ...form, notes: e.target.value })} /></label>
            </div>
            <div className="modalactions">
              <button type="button" className="secondary" onClick={() => setShowForm(false)}>取消</button>
              <button className="primary" disabled={saving}>{saving ? '保存中…' : '保存客户'}</button>
            </div>
          </form>
        </Modal>
      )}
      {followLead && <FollowupModal lead={followLead} onClose={() => setFollowLead(null)} />}
    </>
  )
}
