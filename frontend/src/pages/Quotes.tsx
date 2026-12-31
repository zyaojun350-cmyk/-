import { useRef, useState } from 'react'
import { Download, Eye, FileSpreadsheet, Plus, Trash2, Upload } from 'lucide-react'
import {
  CURRENCIES, QUOTE_STATUS_NAMES, apiDownload, apiJson, fmtDateOnly, fmtDateTime, fmtMoney,
  type Lead, type PriceItem, type PriceList, type Quote,
} from '../api'
import { ErrorAlert, Loading, Modal, ModalError, Pill, useApiData } from '../ui'
import QuoteBuilder from './QuoteBuilder'

const PARSE_LABELS: Record<string, string> = { parsed: '已解析', file_only: '仅保存文件', unparsed: '未解析' }
function parseTone(status: string): 'green' | 'amber' | 'red' {
  if (status === 'parsed') return 'green'
  if (status === 'file_only') return 'amber'
  return 'red'
}
function quoteTone(status: string): 'gray' | 'blue' | 'green' | 'red' | 'amber' {
  if (status === 'draft') return 'gray'
  if (status === 'sent') return 'blue'
  if (status === 'accepted') return 'green'
  if (status === 'rejected') return 'red'
  if (status === 'expired') return 'amber'
  return 'gray'
}

const emptyManual = () => ({ sku: '', name: '', description: '', unit: '', price: '', moq: '', notes: '' })

export default function QuotesPage() {
  const [tab, setTab] = useState<'lists' | 'quotes'>('lists')
  const listsState = useApiData<PriceList[]>('/api/price-lists')
  const quotesState = useApiData<Quote[]>('/api/quotes')
  const leadsState = useApiData<Lead[]>('/api/leads')
  const [selectedList, setSelectedList] = useState<PriceList | null>(null)
  const [itemQuery, setItemQuery] = useState('')
  const [detail, setDetail] = useState<Quote | null>(null)
  const [builderOpen, setBuilderOpen] = useState(false)
  const [manualOpen, setManualOpen] = useState(false)
  const [manual, setManual] = useState(emptyManual())
  const [manualError, setManualError] = useState('')
  const [manualSaving, setManualSaving] = useState(false)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')

  const fileRef = useRef<HTMLInputElement>(null)
  const [uploadName, setUploadName] = useState('')
  const [uploadCurrency, setUploadCurrency] = useState('USD')
  const [uploadNotes, setUploadNotes] = useState('')
  const [uploading, setUploading] = useState(false)

  const priceLists = listsState.data || []
  const quotes = quotesState.data || []
  const leads = leadsState.data || []

  async function handleUpload(e: React.FormEvent) {
    e.preventDefault()
    const file = fileRef.current?.files?.[0]
    if (!file) { setError('请选择要上传的报价表文件（Excel / CSV / PDF）'); return }
    setUploading(true); setError(''); setMessage('')
    try {
      const fd = new FormData()
      fd.append('file', file)
      fd.append('name', uploadName.trim())
      fd.append('currency', uploadCurrency)
      fd.append('notes', uploadNotes.trim())
      const res = await apiJson<PriceList>('/api/price-lists', { method: 'POST', body: fd })
      setSelectedList(res)
      setItemQuery('')
      setMessage(`报价表已上传：${res.parse_message || '已保存'}`)
      setUploadName(''); setUploadNotes('')
      if (fileRef.current) fileRef.current.value = ''
      listsState.reload()
      if (res.parse_status === 'parsed') setTab('lists')
    } catch (err: any) { setError(err?.message || '上传报价表失败') } finally { setUploading(false) }
  }

  async function viewList(id: string) {
    setError('')
    try { const d = await apiJson<PriceList>(`/api/price-lists/${id}`); setSelectedList(d); setItemQuery('') }
    catch (err: any) { setError(err?.message || '加载报价表失败') }
  }
  async function deleteList(l: PriceList) {
    if (!window.confirm(`确定删除报价表「${l.name}」吗？其中的产品价格行也会删除。`)) return
    setError(''); setMessage('')
    try {
      await apiJson(`/api/price-lists/${l.id}`, { method: 'DELETE' })
      if (selectedList?.id === l.id) setSelectedList(null)
      listsState.reload()
      setMessage('报价表已删除')
    } catch (err: any) { setError(err?.message || '删除报价表失败') }
  }
  async function downloadList(l: PriceList) {
    if (!l.source_asset_id) return
    setError('')
    try { await apiDownload(`/api/assets/${l.source_asset_id}/download`, l.original_file_name || l.name) }
    catch (err: any) { setError(err?.message || '下载失败') }
  }
  async function refreshSelectedList(id: string) {
    const d = await apiJson<PriceList>(`/api/price-lists/${id}`)
    setSelectedList(d)
  }
  async function removeItem(item: PriceItem) {
    if (!selectedList) return
    if (!window.confirm(`确定从报价表删除产品「${item.name}」吗？`)) return
    setError('')
    try {
      await apiJson(`/api/price-items/${item.id}`, { method: 'DELETE' })
      await refreshSelectedList(selectedList.id)
      listsState.reload()
    } catch (err: any) { setError(err?.message || '删除产品行失败') }
  }
  function openManual() { setManual(emptyManual()); setManualError(''); setManualOpen(true) }
  async function saveManual(e: React.FormEvent) {
    e.preventDefault()
    if (!selectedList) return
    setManualSaving(true); setManualError('')
    try {
      await apiJson(`/api/price-lists/${selectedList.id}/items`, {
        method: 'POST',
        body: {
          sku: manual.sku || null, name: manual.name.trim(), description: manual.description || null, unit: manual.unit || null,
          price: manual.price === '' ? null : Number(manual.price), moq: manual.moq || null, notes: manual.notes || null,
        },
      })
      await refreshSelectedList(selectedList.id)
      listsState.reload()
      setManualOpen(false)
      setMessage('已添加产品价格行')
    } catch (err: any) { setManualError(err?.message || '保存产品行失败') } finally { setManualSaving(false) }
  }

  async function openQuote(id: string) {
    setError('')
    try { setDetail(await apiJson<Quote>(`/api/quotes/${id}`)) }
    catch (err: any) { setError(err?.message || '加载报价单失败') }
  }
  async function changeQuoteStatus(status: string) {
    if (!detail) return
    setError('')
    try {
      const updated = await apiJson<Quote>(`/api/quotes/${detail.id}`, { method: 'PATCH', body: { status } })
      setDetail(updated); quotesState.reload()
    } catch (err: any) { setError('更新报价单状态失败：' + (err?.message || '')) }
  }
  async function deleteQuote(q: Quote) {
    if (!window.confirm(`确定删除报价单 ${q.quote_no} 吗？`)) return
    setError(''); setMessage('')
    try {
      await apiJson(`/api/quotes/${q.id}`, { method: 'DELETE' })
      if (detail?.id === q.id) setDetail(null)
      quotesState.reload()
      setMessage('报价单已删除')
    } catch (err: any) { setError(err?.message || '删除报价单失败') }
  }
  async function exportQuote(q: Quote) {
    setError('')
    try { await apiDownload(`/api/quotes/${q.id}/export.csv`, `quote-${q.quote_no}.csv`) }
    catch (err: any) { setError(err?.message || '导出失败') }
  }
  function quoteSaved(q: Quote) {
    setBuilderOpen(false); setDetail(q); setTab('quotes'); quotesState.reload()
    setMessage(`报价单 ${q.quote_no} 已保存`)
  }

  const displayItems = (selectedList?.items || []).filter((it: PriceItem) => {
    const q = itemQuery.trim().toLowerCase()
    return !q || (it.name || '').toLowerCase().includes(q) || (it.sku || '').toLowerCase().includes(q) || (it.description || '').toLowerCase().includes(q)
  })

  return (
    <>
      <div className="pagehead">
        <div>
          <div className="eyebrow">QUOTATION CENTER</div>
          <h1>报价管理</h1>
          <p>上传 Excel / CSV 报价表并自动解析成产品价格行，再用这些价格给客户生成报价单。</p>
        </div>
        <button className="primary" onClick={() => setBuilderOpen(true)}><Plus size={17} /> 新建报价单</button>
      </div>
      <div className="tabs">
        <button className={`tab ${tab === 'lists' ? 'active' : ''}`} onClick={() => setTab('lists')}>报价表与价格库（{priceLists.length}）</button>
        <button className={`tab ${tab === 'quotes' ? 'active' : ''}`} onClick={() => setTab('quotes')}>客户报价单（{quotes.length}）</button>
      </div>
      <ErrorAlert error={error} onClose={() => setError('')} />
      {message && <div className="success-msg">{message}</div>}

      {tab === 'lists' && (
        <>
          <form className="panel upload-panel" onSubmit={handleUpload}>
            <div className="panelhead">
              <div><h2>上传报价表</h2><p>支持 .xlsx / .xlsm / .xls / .csv / .pdf；Excel/CSV 自动解析产品明细，PDF 仅保存文件。</p></div>
            </div>
            <div className="upload-row">
              <label className="grow">报价表文件 *<input ref={fileRef} type="file" accept=".xlsx,.xlsm,.xls,.csv,.tsv,.pdf" /></label>
              <label className="grow">报价表名称（可选）<input value={uploadName} onChange={e => setUploadName(e.target.value)} placeholder="例如：2027 美国区经销商价目表" /></label>
              <label>默认币种
                <select value={uploadCurrency} onChange={e => setUploadCurrency(e.target.value)}>
                  {CURRENCIES.map(c => <option key={c}>{c}</option>)}
                </select>
              </label>
              <button className="primary" disabled={uploading}><Upload size={16} /> {uploading ? '上传解析中…' : '上传并解析'}</button>
            </div>
            <div className="smallnote">表头请包含「产品名称」或「型号」以及「单价」；可选列：规格/描述、单位、币种、起订量、备注。列名中英文都可识别，首页/封面页会自动跳过；无法解析时文件仍会保存，可手动添加产品行。</div>
          </form>

          {listsState.loading && !listsState.data ? <Loading /> : (
            <section className="panel">
              <div className="panelhead"><div><h2>已上传报价表</h2><p>点击「查看产品」核对解析结果</p></div><span className="tag">{priceLists.length} 份</span></div>
              <div className="tablewrap">
                <table>
                  <thead><tr><th>报价表名称 / 文件</th><th>币种</th><th>解析状态</th><th>产品行</th><th>上传时间</th><th>操作</th></tr></thead>
                  <tbody>
                    {priceLists.map(l => (
                      <tr key={l.id}>
                        <td><b>{l.name}</b><small>{l.original_file_name || '—'}{l.parse_message ? ` · ${l.parse_message}` : ''}</small></td>
                        <td>{l.currency}</td>
                        <td><Pill tone={parseTone(l.parse_status)}>{PARSE_LABELS[l.parse_status] || l.parse_status}</Pill></td>
                        <td>{l.item_count ?? l.row_count} 行</td>
                        <td>{fmtDateTime(l.created_at)}</td>
                        <td>
                          <div className="actioncell">
                            <button className="rowbtn" onClick={() => viewList(l.id)}><Eye size={12} /> 查看产品</button>
                            <button className="rowbtn" onClick={() => downloadList(l)}><Download size={12} /> 原文件</button>
                            <button className="rowbtn danger" onClick={() => deleteList(l)}><Trash2 size={12} /> 删除</button>
                          </div>
                        </td>
                      </tr>
                    ))}
                    {priceLists.length === 0 && <tr><td colSpan={6} className="empty">还没有上传报价表。上传一份 Excel 或 CSV 价目表即可开始。</td></tr>}
                  </tbody>
                </table>
              </div>
            </section>
          )}

          {selectedList && (
            <section className="panel">
              <div className="panelhead">
                <div>
                  <h2>{selectedList.name} · 产品价格行</h2>
                  <p>{selectedList.parse_message || '—'}（{selectedList.currency}）</p>
                </div>
                <div className="btnrow">
                  <div className="search"><input placeholder="搜索型号、产品名或描述..." value={itemQuery} onChange={e => setItemQuery(e.target.value)} /></div>
                  <button className="secondary" onClick={openManual}><Plus size={15} /> 手动添加产品</button>
                  <button className="secondary" onClick={() => downloadList(selectedList)}><Download size={15} /> 下载原文件</button>
                </div>
              </div>
              {displayItems.length === 0 ? (
                <div className="empty">
                  {selectedList.items && selectedList.items.length > 0 ? '没有匹配的产品' : '这份报价表还没有产品行。可检查表头后重新上传，或点「手动添加产品」逐行录入。'}
                </div>
              ) : (
                <div className="tablewrap">
                  <table>
                    <thead><tr><th>型号</th><th>产品名称</th><th>描述 / 规格</th><th>单位</th><th>单价</th><th>币种</th><th>起订量</th><th>备注</th><th>操作</th></tr></thead>
                    <tbody>
                      {displayItems.slice(0, 500).map(it => (
                        <tr key={it.id}>
                          <td>{it.sku || '—'}</td>
                          <td><b>{it.name}</b></td>
                          <td>{it.description || '—'}</td>
                          <td>{it.unit || '—'}</td>
                          <td>{it.price !== null && it.price !== undefined ? fmtMoney(it.price) : '—'}</td>
                          <td>{it.currency || selectedList.currency}</td>
                          <td>{it.moq || '—'}</td>
                          <td>{it.notes || '—'}</td>
                          <td><button className="rowbtn danger" onClick={() => removeItem(it)}><Trash2 size={12} /> 删除</button></td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                  {displayItems.length > 500 && <div className="smallnote">仅显示前 500 行，请用搜索缩小范围。</div>}
                </div>
              )}
            </section>
          )}
        </>
      )}

      {tab === 'quotes' && (
        <section className="panel">
          <div className="panelhead">
            <div><h2>客户报价单</h2><p>报价金额由明细自动计算；可导出 CSV 发给客户或继续整理成正式文件。</p></div>
            <button className="secondary" onClick={() => setBuilderOpen(true)}><Plus size={15} /> 新建报价单</button>
          </div>
          {quotesState.loading && !quotesState.data ? <Loading /> : (
            <div className="tablewrap">
              <table>
                <thead><tr><th>报价单号</th><th>客户</th><th>金额</th><th>状态</th><th>明细</th><th>有效期至</th><th>创建时间</th><th>操作</th></tr></thead>
                <tbody>
                  {quotes.map(q => (
                    <tr key={q.id}>
                      <td><b>{q.quote_no}</b></td>
                      <td>{q.customer_name || q.lead_company || '—'}</td>
                      <td>{fmtMoney(q.total, q.currency)}</td>
                      <td><Pill tone={quoteTone(q.status)}>{QUOTE_STATUS_NAMES[q.status] || q.status}</Pill></td>
                      <td>{q.item_count ?? q.items?.length ?? 0} 项</td>
                      <td>{fmtDateOnly(q.valid_until)}</td>
                      <td>{fmtDateTime(q.created_at)}</td>
                      <td>
                        <div className="actioncell">
                          <button className="rowbtn" onClick={() => openQuote(q.id)}><Eye size={12} /> 查看</button>
                          <button className="rowbtn" onClick={() => exportQuote(q)}><Download size={12} /> CSV</button>
                          <button className="rowbtn danger" onClick={() => deleteQuote(q)}><Trash2 size={12} /> 删除</button>
                        </div>
                      </td>
                    </tr>
                  ))}
                  {quotes.length === 0 && <tr><td colSpan={8} className="empty">还没有报价单。点「新建报价单」从报价表选择产品生成。</td></tr>}
                </tbody>
              </table>
            </div>
          )}
        </section>
      )}

      {builderOpen && (
        <QuoteBuilder
          leads={leads}
          priceLists={priceLists}
          onClose={() => setBuilderOpen(false)}
          onSaved={quoteSaved}
        />
      )}

      {manualOpen && selectedList && (
        <Modal title="手动添加产品行" subtitle={`${selectedList.name} · 币种 ${selectedList.currency}`} onClose={() => setManualOpen(false)}>
          <form onSubmit={saveManual}>
            <ModalError error={manualError} />
            <div className="formgrid">
              <label>产品名称 *<input required value={manual.name} onChange={e => setManual({ ...manual, name: e.target.value })} /></label>
              <label>型号<input value={manual.sku} onChange={e => setManual({ ...manual, sku: e.target.value })} /></label>
              <label>描述 / 规格<input value={manual.description} onChange={e => setManual({ ...manual, description: e.target.value })} /></label>
              <label>单位<input value={manual.unit} onChange={e => setManual({ ...manual, unit: e.target.value })} /></label>
              <label>单价<input type="number" min="0" step="0.01" value={manual.price} onChange={e => setManual({ ...manual, price: e.target.value })} /></label>
              <label>起订量<input value={manual.moq} onChange={e => setManual({ ...manual, moq: e.target.value })} /></label>
              <label className="full">备注<input value={manual.notes} onChange={e => setManual({ ...manual, notes: e.target.value })} /></label>
            </div>
            <div className="modalactions">
              <button type="button" className="secondary" onClick={() => setManualOpen(false)}>取消</button>
              <button className="primary" disabled={manualSaving}>{manualSaving ? '保存中…' : '添加产品行'}</button>
            </div>
          </form>
        </Modal>
      )}

      {detail && (
        <Modal title={`报价单 ${detail.quote_no}`} subtitle={`${detail.customer_name || detail.lead_company || '—'} · 创建于 ${fmtDateTime(detail.created_at)}`} onClose={() => setDetail(null)} wide>
          <div className="quote-meta">
            <div><span>币种</span><b>{detail.currency}</b></div>
            <div><span>有效期至</span><b>{fmtDateOnly(detail.valid_until)}</b></div>
            <div>
              <span>状态</span>
              <select className="filter-select" value={detail.status} onChange={e => changeQuoteStatus(e.target.value)}>
                {Object.entries(QUOTE_STATUS_NAMES).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
              </select>
            </div>
            <div className="grow"><span>备注</span><b>{detail.notes || '—'}</b></div>
          </div>
          <div className="tablewrap">
            <table>
              <thead><tr><th>型号</th><th>产品名称</th><th>描述</th><th>单位</th><th>数量</th><th>单价</th><th>金额</th></tr></thead>
              <tbody>
                {(detail.items || []).map((it, idx) => (
                  <tr key={it.id || idx}>
                    <td>{it.sku || '—'}</td>
                    <td><b>{it.name}</b></td>
                    <td>{it.description || '—'}</td>
                    <td>{it.unit || '—'}</td>
                    <td>{Number(it.qty)}</td>
                    <td>{fmtMoney(it.unit_price)}</td>
                    <td>{fmtMoney(it.amount)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="quote-total">合计：<b>{fmtMoney(detail.total, detail.currency)}</b></div>
          <button className="primary" onClick={async()=>{
            try {await apiJson('/api/quotes/'+detail.id+'/review',{method:'POST'});window.alert('已提交审批中心，仅限模拟发送')}
            catch(e:any){window.alert(e.message)}
          }}>提交报价审核</button>
          <div className="modalactions">
            <button type="button" className="secondary" onClick={() => exportQuote(detail)}><Download size={15} /> 导出 CSV</button>
            <button type="button" className="secondary" onClick={() => deleteQuote(detail)}><Trash2 size={15} /> 删除报价单</button>
            <button type="button" className="primary" onClick={() => setDetail(null)}>关闭</button>
          </div>
        </Modal>
      )}
    </>
  )
}
