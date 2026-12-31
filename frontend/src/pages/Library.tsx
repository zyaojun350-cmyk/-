import { useEffect, useRef, useState } from 'react'
import { Download, Eye, FileSpreadsheet, FileText, Image as ImageIcon, Paperclip, Search, Trash2, Upload } from 'lucide-react'
import { ASSET_CATEGORIES, UPLOAD_CATEGORIES, apiBlob, apiDownload, apiJson, fmtDateTime, fmtSize, isImageAsset, isPdfAsset, type Asset } from '../api'
import { ErrorAlert, Loading, useApiData } from '../ui'

function FileTypeIcon({ asset }: { asset: Asset }) {
  const name = (asset.file_name || '').toLowerCase()
  if (isImageAsset(asset)) return <ImageIcon size={30} />
  if (name.endsWith('.pdf')) return <FileText size={30} />
  if (/\.(xlsx?|xlsm|csv|tsv)$/.test(name)) return <FileSpreadsheet size={30} />
  return <Paperclip size={30} />
}

export default function LibraryPage({ setPage }: { setPage: (page: string) => void }) {
  const [category, setCategory] = useState('')
  const [query, setQuery] = useState('')
  const [debounced, setDebounced] = useState('')
  const [uploadCategory, setUploadCategory] = useState('产品图')
  const [uploadNotes, setUploadNotes] = useState('')
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const inputRef = useRef<HTMLInputElement>(null)
  const [thumbs, setThumbs] = useState<Record<string, string>>({})

  useEffect(() => { const timer = setTimeout(() => setDebounced(query), 250); return () => clearTimeout(timer) }, [query])
  const path = `/api/assets?${category ? `category=${encodeURIComponent(category)}&` : ''}q=${encodeURIComponent(debounced)}`
  const { data, loading, error, setError, reload } = useApiData<Asset[]>(path)
  const assets = data || []

  useEffect(() => {
    const images = (data || []).filter(isImageAsset)
    let cancelled = false
    const created: string[] = []
    setThumbs({})
    images.forEach(async a => {
      try {
        const blob = await apiBlob(`/api/assets/${a.id}/download`)
        if (cancelled) return
        const url = URL.createObjectURL(blob)
        created.push(url)
        setThumbs(prev => ({ ...prev, [a.id]: url }))
      } catch {}
    })
    return () => { cancelled = true; created.forEach(url => URL.revokeObjectURL(url)) }
  }, [data])

  async function handleUpload(e: React.FormEvent) {
    e.preventDefault()
    const files = Array.from(inputRef.current?.files || [])
    if (files.length === 0) { setError('请先选择要上传的文件'); return }
    setBusy(true); setError(''); setMessage('')
    let ok = 0
    const failures: string[] = []
    for (const file of files) {
      const fd = new FormData()
      fd.append('file', file)
      fd.append('category', uploadCategory)
      fd.append('notes', uploadNotes)
      fd.append('title', file.name.replace(/\.[^.]+$/, ''))
      try { await apiJson('/api/assets', { method: 'POST', body: fd }); ok++ }
      catch (err: any) { failures.push(`${file.name}：${err?.message || '上传失败'}`) }
    }
    setBusy(false)
    if (inputRef.current) inputRef.current.value = ''
    if (ok > 0) { setMessage(`已上传 ${ok} 个文件`); setUploadNotes(''); reload() }
    if (failures.length > 0) setError(failures.join('；'))
  }

  async function remove(a: Asset) {
    if (!window.confirm(`确定删除「${a.title}」吗？删除后不可恢复。`)) return
    setError(''); setMessage('')
    try { await apiJson(`/api/assets/${a.id}`, { method: 'DELETE' }); reload() }
    catch (err: any) { setError(err?.message || '删除失败') }
  }

  async function preview(a: Asset) {
    setError('')
    try {
      if (isImageAsset(a) && thumbs[a.id]) { window.open(thumbs[a.id], '_blank', 'noopener'); return }
      const blob = await apiBlob(`/api/assets/${a.id}/download`)
      const url = URL.createObjectURL(blob)
      window.open(url, '_blank', 'noopener')
      setTimeout(() => URL.revokeObjectURL(url), 60000)
    } catch (err: any) { setError(err?.message || '预览失败') }
  }

  async function download(a: Asset) {
    setError('')
    try { await apiDownload(`/api/assets/${a.id}/download`, a.file_name || a.title) }
    catch (err: any) { setError(err?.message || '下载失败') }
  }

  const totalSize = assets.reduce((sum, a) => sum + Number(a.file_size || 0), 0)
  const cats = ['', ...ASSET_CATEGORIES]

  return (
    <>
      <div className="pagehead">
        <div>
          <div className="eyebrow">MATERIAL LIBRARY</div>
          <h1>资料图库</h1>
          <p>上传产品图、目录、公司资料、认证证书、案例图和营销素材；文件保存在数据库，可随时下载。</p>
        </div>
        <button className="secondary" onClick={() => setPage('quotes')}><FileSpreadsheet size={16} /> 上传报价表</button>
      </div>
      <form className="panel upload-panel" onSubmit={handleUpload}>
        <div className="panelhead"><div><h2>上传资料</h2><p>支持 JPG / PNG / WebP / PDF / Word / Excel / CSV / PPT / TXT / ZIP，单文件不超过 20MB</p></div></div>
        <div className="upload-row">
          <label className="grow">选择文件
            <input ref={inputRef} type="file" multiple accept=".jpg,.jpeg,.png,.webp,.gif,.bmp,.pdf,.doc,.docx,.xls,.xlsx,.xlsm,.csv,.txt,.ppt,.pptx,.zip" />
          </label>
          <label>资料分类
            <select value={uploadCategory} onChange={e => setUploadCategory(e.target.value)}>
              {UPLOAD_CATEGORIES.map(c => <option key={c}>{c}</option>)}
            </select>
          </label>
          <label className="grow">备注（可选）
            <input value={uploadNotes} onChange={e => setUploadNotes(e.target.value)} placeholder="例如：2027 新款目录 / 公司简介" />
          </label>
          <button className="primary" disabled={busy}><Upload size={16} /> {busy ? '上传中…' : '上传'}</button>
        </div>
        <div className="smallnote">报价表请到「报价管理 → 报价表」上传，Excel/CSV 会自动解析成产品价格行；本页上传的报价表只作为文件保存。文件存于数据库，不占用服务器磁盘。</div>
      </form>
      <ErrorAlert error={error} onClose={() => setError('')} />
      {message && <div className="success-msg">{message}</div>}
      <div className="toolbar">
        <div className="btnrow">
          <div className="search"><Search size={17} /><input placeholder="搜索资料标题、文件名或备注..." value={query} onChange={e => setQuery(e.target.value)} /></div>
          <div className="chip-row">
            {cats.map(c => (
              <button type="button" key={c || 'all'} className={`chip ${category === c ? 'active' : ''}`} onClick={() => setCategory(c)}>{c || '全部'}</button>
            ))}
          </div>
        </div>
        <span>{assets.length} 个文件 · {fmtSize(totalSize)}</span>
      </div>
      {loading && !data ? <Loading /> : assets.length === 0 ? (
        <div className="panel empty">暂时没有资料。选择文件后点「上传」即可。</div>
      ) : (
        <div className="file-grid">
          {assets.map(a => (
            <div className="file-card" key={a.id}>
              <div className="file-thumb">
                {isImageAsset(a) ? (thumbs[a.id] ? <img src={thumbs[a.id]} alt={a.title} /> : <span className="smallnote">图片加载中…</span>) : <FileTypeIcon asset={a} />}
              </div>
              <div className="file-body">
                <div className="file-title" title={a.title}>{a.title}</div>
                <div className="file-meta">{a.file_name || '—'}</div>
                <div className="file-meta"><span className="pill gray">{a.category}</span> {fmtSize(a.file_size)}</div>
                <div className="file-meta">{fmtDateTime(a.created_at)}</div>
                {a.notes && <div className="file-notes">{a.notes}</div>}
                <div className="file-actions">
                  {(isImageAsset(a) || isPdfAsset(a)) && <button className="rowbtn" onClick={() => preview(a)}><Eye size={12} /> 预览</button>}
                  <button className="rowbtn" onClick={() => download(a)}><Download size={12} /> 下载</button>
                  {a.category === '报价表' ? (
                    <button className="rowbtn" onClick={() => setPage('quotes')}><FileSpreadsheet size={12} /> 报价管理</button>
                  ) : (
                    <button className="rowbtn danger" onClick={() => remove(a)}><Trash2 size={12} /> 删除</button>
                  )}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </>
  )
}
