import { useState } from 'react'
import { Pencil, Plus, Trash2 } from 'lucide-react'
import { MARKETING_CHANNELS, MARKETING_STATUS_NAMES, apiJson, fmtDateOnly, type Asset, type MarketingItem } from '../api'
import { ErrorAlert, Loading, Modal, ModalError, Pill, useApiData } from '../ui'

type MarketingForm = {
  title: string; channel: string; content: string; asset_id: string; planned_date: string; status: string; notes: string
}
const emptyForm = (): MarketingForm => ({ title: '', channel: 'Instagram', content: '', asset_id: '', planned_date: '', status: 'planned', notes: '' })
const fromItem = (m: MarketingItem): MarketingForm => ({
  title: m.title || '', channel: m.channel || 'Instagram', content: m.content || '', asset_id: m.asset_id || '',
  planned_date: (m.planned_date || '').slice(0, 10), status: m.status || 'planned', notes: m.notes || '',
})
const statusTone = (s: string): 'gray' | 'amber' | 'blue' | 'green' | 'red' => {
  if (s === 'planned') return 'blue'
  if (s === 'draft' || s === 'ready') return 'amber'
  if (s === 'published') return 'green'
  if (s === 'cancelled') return 'red'
  return 'gray'
}

export default function MarketingPage() {
  const { data, loading, error, setError, reload } = useApiData<MarketingItem[]>('/api/marketing')
  const { data: assetData } = useApiData<Asset[]>('/api/assets')
  const [showForm, setShowForm] = useState(false)
  const [editing, setEditing] = useState<MarketingItem | null>(null)
  const [form, setForm] = useState<MarketingForm>(emptyForm())
  const [formError, setFormError] = useState('')
  const [saving, setSaving] = useState(false)
  const items = data || []
  const assets = assetData || []

  function openAdd() { setEditing(null); setForm(emptyForm()); setFormError(''); setShowForm(true) }
  function openEdit(m: MarketingItem) { setEditing(m); setForm(fromItem(m)); setFormError(''); setShowForm(true) }

  async function submit(e: React.FormEvent) {
    e.preventDefault()
    setSaving(true); setFormError('')
    try {
      const payload = { ...form, asset_id: form.asset_id || null, planned_date: form.planned_date || null }
      if (editing) await apiJson(`/api/marketing/${editing.id}`, { method: 'PATCH', body: payload })
      else await apiJson('/api/marketing', { method: 'POST', body: payload })
      setShowForm(false); setEditing(null); reload()
    } catch (err: any) { setFormError(err?.message || '保存营销计划失败') } finally { setSaving(false) }
  }

  async function remove(m: MarketingItem) {
    if (!window.confirm(`确定删除营销计划「${m.title}」吗？`)) return
    setError('')
    try { await apiJson(`/api/marketing/${m.id}`, { method: 'DELETE' }); reload() }
    catch (err: any) { setError('删除失败：' + (err?.message || '')) }
  }

  return (
    <>
      <div className="pagehead">
        <div>
          <div className="eyebrow">GLOBAL MARKETING</div>
          <h1>营销管理</h1>
          <p>规划 Instagram / Pinterest / LinkedIn 等渠道的内容与发布时间，关联已上传的素材。当前不会自动发布。</p>
        </div>
        <button className="primary" onClick={openAdd}><Plus size={17} /> 新建营销计划</button>
      </div>
      <div className="notice">此处用于登记内容计划与素材关联，不会自动发布到任何社媒账号，也不调用 AI 写文案。</div>
      <ErrorAlert error={error} onClose={() => setError('')} />
      {loading && !data ? <Loading /> : (
        <section className="panel">
          <div className="tablewrap">
            <table>
              <thead><tr><th>标题</th><th>渠道</th><th>关联资料</th><th>计划日期</th><th>状态</th><th>操作</th></tr></thead>
              <tbody>
                {items.map(m => (
                  <tr key={m.id}>
                    <td><b>{m.title}</b><small>{m.content || m.notes || '—'}</small></td>
                    <td>{m.channel}</td>
                    <td>{m.asset_title || '—'}</td>
                    <td>{fmtDateOnly(m.planned_date)}</td>
                    <td><Pill tone={statusTone(m.status)}>{MARKETING_STATUS_NAMES[m.status] || m.status}</Pill></td>
                    <td>
                      <div className="actioncell">
                        <button className="rowbtn" onClick={() => openEdit(m)}><Pencil size={12} /> 编辑</button>
                        <button className="rowbtn danger" onClick={() => remove(m)}><Trash2 size={12} /> 删除</button>
                      </div>
                    </td>
                  </tr>
                ))}
                {items.length === 0 && <tr><td colSpan={6} className="empty">还没有营销计划</td></tr>}
              </tbody>
            </table>
          </div>
        </section>
      )}
      {showForm && (
        <Modal title={editing ? '编辑营销计划' : '新建营销计划'} subtitle="安排内容主题、渠道、素材与计划日期" onClose={() => setShowForm(false)} wide>
          <form onSubmit={submit}>
            <ModalError error={formError} />
            <div className="formgrid">
              <label>标题 *<input required value={form.title} onChange={e => setForm({ ...form, title: e.target.value })} /></label>
              <label>渠道
                <select value={form.channel} onChange={e => setForm({ ...form, channel: e.target.value })}>
                  {MARKETING_CHANNELS.map(c => <option key={c}>{c}</option>)}
                </select>
              </label>
              <label>计划日期<input type="date" value={form.planned_date} onChange={e => setForm({ ...form, planned_date: e.target.value })} /></label>
              <label>状态
                <select value={form.status} onChange={e => setForm({ ...form, status: e.target.value })}>
                  {Object.entries(MARKETING_STATUS_NAMES).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
                </select>
              </label>
              <label className="full">关联资料（可选）
                <select value={form.asset_id} onChange={e => setForm({ ...form, asset_id: e.target.value })}>
                  <option value="">不关联</option>
                  {assets.map(a => <option key={a.id} value={a.id}>{a.title}（{a.category}）</option>)}
                </select>
              </label>
              <label className="full">内容/文案要点<textarea rows={3} placeholder="例如：展示别墅客厅灯光层次，突出 3000K 暖光…" value={form.content} onChange={e => setForm({ ...form, content: e.target.value })} /></label>
              <label className="full">备注<textarea rows={2} value={form.notes} onChange={e => setForm({ ...form, notes: e.target.value })} /></label>
            </div>
            <div className="modalactions">
              <button type="button" className="secondary" onClick={() => setShowForm(false)}>取消</button>
              <button className="primary" disabled={saving}>{saving ? '保存中…' : '保存营销计划'}</button>
            </div>
          </form>
        </Modal>
      )}
    </>
  )
}
