import { useEffect, useState } from 'react'
import { FileSpreadsheet, Plus, Search, Trash2 } from 'lucide-react'
import { CURRENCIES, apiJson, fmtMoney, type Lead, type PriceItem, type PriceList, type Quote } from '../api'
import { Modal, ModalError } from '../ui'

type DraftItem = {
  key: string; price_item_id: string; sku: string; name: string; description: string; unit: string; qty: string; unit_price: string; notes: string
}
const newRow = (): DraftItem => ({
  key: Math.random().toString(36).slice(2), price_item_id: '', sku: '', name: '', description: '', unit: '', qty: '1', unit_price: '', notes: '',
})

function ProductPicker({ priceLists, onAdd, onClose, onCurrency }: {
  priceLists: PriceList[]; onAdd: (item: PriceItem, currency: string) => void; onClose: () => void; onCurrency: (currency: string) => void
}) {
  const [listId, setListId] = useState(priceLists[0]?.id || '')
  const [items, setItems] = useState<PriceItem[]>([])
  const [search, setSearch] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [added, setAdded] = useState(0)

  useEffect(() => {
    if (!listId) { setItems([]); return }
    let alive = true
    setLoading(true); setError(''); setItems([])
    apiJson<PriceList>(`/api/price-lists/${listId}`)
      .then(d => { if (alive) setItems(d.items || []) })
      .catch((e: any) => { if (alive) setError(e?.message || '加载报价表失败') })
      .finally(() => { if (alive) setLoading(false) })
    return () => { alive = false }
  }, [listId])

  const currentList = priceLists.find(p => p.id === listId)
  const filtered = items.filter(i => {
    const q = search.trim().toLowerCase()
    return !q || (i.name || '').toLowerCase().includes(q) || (i.sku || '').toLowerCase().includes(q) || (i.description || '').toLowerCase().includes(q)
  })

  function chooseList(id: string) {
    setListId(id)
    const list = priceLists.find(p => p.id === id)
    if (list) onCurrency(list.currency || 'USD')
  }

  return (
    <Modal title="从报价表添加产品" subtitle="选择一份报价表，把产品行加入报价单；单价和数量可稍后修改" onClose={onClose} wide>
      <div className="picker-bar">
        <label>报价表
          <select value={listId} onChange={e => chooseList(e.target.value)}>
            {priceLists.length === 0 && <option value="">暂无报价表</option>}
            {priceLists.map(p => <option key={p.id} value={p.id}>{p.name}（{p.currency} · {p.item_count ?? p.row_count ?? p.items?.length ?? 0} 行）</option>)}
          </select>
        </label>
        <div className="search"><Search size={16} /><input placeholder="搜索产品名、型号或描述..." value={search} onChange={e => setSearch(e.target.value)} /></div>
      </div>
      {error && <ModalError error={error} />}
      {currentList && <div className="smallnote">当前报价表：{currentList.name} · {currentList.currency}。添加产品后会把报价单币种设为 {currentList.currency}，不同币种请手动核对。</div>}
      {loading ? <div className="loading">加载产品中…</div> : filtered.length === 0 ? (
        <div className="empty">{items.length === 0 ? '这份报价表还没有产品行，可回到报价管理手动添加' : '没有匹配的产品'}</div>
      ) : (
        <div className="tablewrap picker-table">
          <table>
            <thead><tr><th>型号</th><th>产品名称</th><th>描述</th><th>单位</th><th>单价</th><th>操作</th></tr></thead>
            <tbody>
              {filtered.slice(0, 300).map(item => (
                <tr key={item.id}>
                  <td>{item.sku || '—'}</td>
                  <td><b>{item.name}</b></td>
                  <td>{item.description || '—'}</td>
                  <td>{item.unit || '—'}</td>
                  <td>{fmtMoney(item.price, item.currency || currentList?.currency)}</td>
                  <td><button type="button" className="rowbtn" onClick={() => { onAdd(item, currentList?.currency || 'USD'); setAdded(n => n + 1) }}><Plus size={12} /> 添加</button></td>
                </tr>
              ))}
            </tbody>
          </table>
          {filtered.length > 300 && <div className="smallnote">仅显示前 300 行，请用搜索缩小范围。</div>}
        </div>
      )}
      <div className="modalactions">
        {added > 0 && <span className="smallnote">已添加 {added} 个产品</span>}
        <button type="button" className="secondary" onClick={onClose}>完成</button>
      </div>
    </Modal>
  )
}

export default function QuoteBuilder({ leads, priceLists, onClose, onSaved }: {
  leads: Lead[]; priceLists: PriceList[]; onClose: () => void; onSaved: (quote: Quote) => void
}) {
  const [leadId, setLeadId] = useState('')
  const [customerName, setCustomerName] = useState('')
  const [currency, setCurrency] = useState('USD')
  const [validUntil, setValidUntil] = useState('')
  const [notes, setNotes] = useState('')
  const [items, setItems] = useState<DraftItem[]>([newRow()])
  const [pickerOpen, setPickerOpen] = useState(false)
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)

  function chooseLead(id: string) {
    setLeadId(id)
    const lead = leads.find(l => l.id === id)
    if (lead) setCustomerName(lead.company_name)
    else if (!id) setCustomerName('')
  }
  function updateItem(key: string, patch: Partial<DraftItem>) {
    setItems(prev => prev.map(it => it.key === key ? { ...it, ...patch } : it))
  }
  function addFromPriceItem(item: PriceItem, listCurrency: string) {
    setItems(prev => {
      const firstIsEmpty = prev.length === 1 && !prev[0].name.trim()
      const row: DraftItem = {
        key: Math.random().toString(36).slice(2), price_item_id: item.id, sku: item.sku || '', name: item.name,
        description: item.description || '', unit: item.unit || '', qty: '1',
        unit_price: item.price !== null && item.price !== undefined ? String(Number(item.price)) : '', notes: item.notes || '',
      }
      return firstIsEmpty ? [row] : [...prev, row]
    })
    if (listCurrency) setCurrency(listCurrency)
  }
  function addBlank() { setItems(prev => [...prev, newRow()]) }
  function removeRow(key: string) { setItems(prev => prev.length === 1 ? [newRow()] : prev.filter(it => it.key !== key)) }

  const total = items.reduce((sum, it) => sum + (Number(it.qty) || 0) * (Number(it.unit_price) || 0), 0)

  async function save(e: React.FormEvent) {
    e.preventDefault()
    setError('')
    const validItems = items.filter(it => it.name.trim())
    if (!leadId && !customerName.trim()) { setError('请选择客户或填写客户名称'); return }
    if (validItems.length === 0) { setError('请至少添加一个产品行（可点「从报价表添加产品」）'); return }
    for (const it of validItems) {
      if (!(Number(it.qty) > 0)) { setError(`「${it.name}」的数量必须大于 0`); return }
      if (!(Number(it.unit_price) >= 0)) { setError(`「${it.name}」的单价必须是不小于 0 的数字`); return }
    }
    setSaving(true)
    try {
      const payload = {
        lead_id: leadId || null, customer_name: customerName.trim() || null, currency, valid_until: validUntil || null,
        notes: notes.trim() || null, status: 'draft',
        items: validItems.map(it => ({
          price_item_id: it.price_item_id || null, sku: it.sku || null, name: it.name.trim(), description: it.description || null,
          unit: it.unit || null, qty: Number(it.qty), unit_price: Number(it.unit_price), notes: it.notes || null,
        })),
      }
      const quote = await apiJson<Quote>('/api/quotes', { method: 'POST', body: payload })
      onSaved(quote)
    } catch (err: any) { setError(err?.message || '保存报价单失败') } finally { setSaving(false) }
  }

  return (
    <Modal title="新建报价单" subtitle="选择客户，从报价表添加产品，核对数量和单价后保存" onClose={onClose} wide>
      <form onSubmit={save}>
        <ModalError error={error} />
        <div className="formgrid">
          <label>关联客户（可选）
            <select value={leadId} onChange={e => chooseLead(e.target.value)}>
              <option value="">手动输入客户名称</option>
              {leads.map(l => <option key={l.id} value={l.id}>{l.company_name}{l.contact_name ? `（${l.contact_name}）` : ''}</option>)}
            </select>
          </label>
          <label>客户名称 *<input required value={customerName} onChange={e => setCustomerName(e.target.value)} placeholder="选择客户后会自动填入，也可手动修改" /></label>
          <label>币种
            <select value={currency} onChange={e => setCurrency(e.target.value)}>
              {CURRENCIES.map(c => <option key={c}>{c}</option>)}
            </select>
          </label>
          <label>报价有效期至<input type="date" value={validUntil} onChange={e => setValidUntil(e.target.value)} /></label>
          <label className="full">备注<input value={notes} onChange={e => setNotes(e.target.value)} placeholder="例如：FOB 深圳，交期 25 天，含税…" /></label>
        </div>
        <div className="qtable-head">
          <div><h3>报价明细</h3><p className="smallnote">单价为 0 也可保存（例如赠送项），数量必须大于 0。保存后仍可修改状态。</p></div>
          <div className="btnrow">
            <button type="button" className="secondary" onClick={() => setPickerOpen(true)}><FileSpreadsheet size={15} /> 从报价表添加产品</button>
            <button type="button" className="secondary" onClick={addBlank}><Plus size={15} /> 添加空白行</button>
          </div>
        </div>
        <div className="tablewrap qtable-wrap">
          <table className="qtable">
            <thead><tr><th>产品名称 *</th><th>型号</th><th>描述</th><th>单位</th><th>数量</th><th>单价</th><th>金额</th><th></th></tr></thead>
            <tbody>
              {items.map(it => (
                <tr key={it.key}>
                  <td><input value={it.name} onChange={e => updateItem(it.key, { name: e.target.value })} placeholder="产品名称" /></td>
                  <td><input value={it.sku} onChange={e => updateItem(it.key, { sku: e.target.value })} placeholder="型号" /></td>
                  <td><input value={it.description} onChange={e => updateItem(it.key, { description: e.target.value })} placeholder="规格/描述" /></td>
                  <td><input value={it.unit} onChange={e => updateItem(it.key, { unit: e.target.value })} placeholder="单位" /></td>
                  <td><input type="number" min="0" step="0.01" value={it.qty} onChange={e => updateItem(it.key, { qty: e.target.value })} /></td>
                  <td><input type="number" min="0" step="0.01" value={it.unit_price} onChange={e => updateItem(it.key, { unit_price: e.target.value })} /></td>
                  <td className="num">{fmtMoney((Number(it.qty) || 0) * (Number(it.unit_price) || 0))}</td>
                  <td><button type="button" className="rowbtn danger" onClick={() => removeRow(it.key)} title="删除行"><Trash2 size={12} /></button></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="quote-total">合计：<b>{fmtMoney(total, currency)}</b></div>
        <div className="modalactions">
          <button type="button" className="secondary" onClick={onClose}>取消</button>
          <button className="primary" disabled={saving}>{saving ? '保存中…' : '保存报价单'}</button>
        </div>
      </form>
      {pickerOpen && (
        <ProductPicker
          priceLists={priceLists}
          onClose={() => setPickerOpen(false)}
          onAdd={addFromPriceItem}
          onCurrency={setCurrency}
        />
      )}
    </Modal>
  )
}
