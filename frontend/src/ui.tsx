// 共享 UI 小组件与数据加载 Hook
import { useEffect, useState, type ReactNode } from 'react'
import { Bot, X } from 'lucide-react'
import { AGENT_NAMES, STAGE_NAMES, TASK_STATUS_NAMES, apiJson, fmtDateTime, type Lead, type Task } from './api'

export function Modal({ title, subtitle, onClose, children, wide = false }: { title: string; subtitle?: string; onClose: () => void; children: ReactNode; wide?: boolean }) {
  return (
    <div className="modalback" onMouseDown={e => { if (e.target === e.currentTarget) onClose() }}>
      <div className={`modal ${wide ? 'wide' : ''}`}>
        <div className="modalhead">
          <div><h2>{title}</h2>{subtitle && <p>{subtitle}</p>}</div>
          <button type="button" className="iconbtn" onClick={onClose} aria-label="关闭"><X size={18} /></button>
        </div>
        {children}
      </div>
    </div>
  )
}

export function ErrorAlert({ error, onClose }: { error: string; onClose?: () => void }) {
  if (!error) return null
  return <div className="alert">{error}{onClose && <button onClick={onClose}>关闭</button>}</div>
}

export function Pill({ tone = 'gray', children }: { tone?: 'gray' | 'amber' | 'green' | 'red' | 'blue'; children: ReactNode }) {
  return <span className={`pill ${tone}`}>{children}</span>
}

export function Loading({ text = '加载中…' }: { text?: string }) {
  return <div className="loading">{text}</div>
}

export function ModalError({ error }: { error: string }) {
  if (!error) return null
  return <div className="form-error">{error}</div>
}

export function useApiData<T = any>(path: string) {
  const [data, setData] = useState<T | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [tick, setTick] = useState(0)
  useEffect(() => {
    if (!/^\/api\/(leads|agents|inquiries|dashboard|quotes)/.test(path)) return
    const sync=()=>{if(!document.hidden && navigator.onLine) setTick(n=>n+1)}
    const timer=setInterval(sync,30000)
    window.addEventListener('online',sync)
    document.addEventListener('visibilitychange',sync)
    return ()=>{clearInterval(timer);window.removeEventListener('online',sync);document.removeEventListener('visibilitychange',sync)}
  },[path])
  useEffect(() => {
    let alive = true
    setLoading(true)
    setError('')
    apiJson<T>(path)
      .then(d => { if (alive) setData(d) })
      .catch((e: any) => { if (alive) setError(e?.message || '加载失败') })
      .finally(() => { if (alive) setLoading(false) })
    return () => { alive = false }
  }, [path, tick])
  return { data, setData, loading, error, setError, reload: () => setTick(t => t + 1) }
}

export function Stat({ icon, label, value, note }: { icon: ReactNode; label: string; value: ReactNode; note: string }) {
  return <div className="stat"><div className="stathead"><span>{label}</span><i>{icon}</i></div><strong>{value}</strong><small>{note}</small></div>
}

export function LeadTable({ leads }: { leads: Lead[] }) {
  return (
    <div className="tablewrap">
      <table>
        <thead><tr><th>公司 / 联系人</th><th>国家</th><th>客户类型</th><th>需求方向</th><th>阶段</th></tr></thead>
        <tbody>
          {leads.map(l => (
            <tr key={l.id}>
              <td><b>{l.company_name}</b><small>{l.contact_name || '未填写联系人'}</small></td>
              <td>{l.country || '—'}</td>
              <td>{l.customer_type || '—'}</td>
              <td>{l.interest || '—'}</td>
              <td><span className="stage">{STAGE_NAMES[l.stage] || l.stage}</span></td>
            </tr>
          ))}
          {leads.length === 0 && <tr><td colSpan={5} className="empty">暂无客户记录</td></tr>}
        </tbody>
      </table>
    </div>
  )
}

export function TaskList({ tasks, action }: { tasks: Task[]; action: (id: string, act: 'approve' | 'reject' | 'simulate' | 'revoke') => void }) {
  return (
    <div className="tasklist">
      {tasks.map(t => (
        <div className="taskrow" key={t.id}>
          <div className="taskglyph"><Bot size={18} /></div>
          <div className="taskinfo">
            <b>{t.title}</b>
            {t.task_type === 'quote_review' && t.input && <div style={{whiteSpace:'pre-wrap',overflowWrap:'anywhere'}}>
              {t.input.customer_name} · {t.input.currency} {Number(t.input.total).toFixed(2)} · 有效期至 {t.input.valid_until || '未指定'}
              {t.input.items?.map((i,n)=><div key={n}>{i.sku} {i.name} {i.description} × {i.qty} {i.unit} @ {i.unit_price} {i.notes}</div>)}
              {t.input.notes}<div>{t.result?.receipt}</div></div>}
            <small>{AGENT_NAMES[t.agent_code] || t.agent_code} · {fmtDateTime(t.created_at)}</small>
          </div>
          <span className={`status ${t.status}`}>{TASK_STATUS_NAMES[t.status] || t.status}</span>
          {t.status === 'approved' && <div className="taskactions">
            {t.task_type === 'quote_review' && <button onClick={()=>action(t.id,'simulate')}>模拟发送</button>}
            <button onClick={()=>action(t.id,'revoke')}>撤销</button></div>}
          {(t.status === 'needs_approval' || t.status === 'queued') && (
            <div className="taskactions">
              <button onClick={() => action(t.id, 'approve')}>批准</button>
              <button onClick={() => action(t.id, 'reject')}>拒绝</button>
            </div>
          )}
        </div>
      ))}
      {tasks.length === 0 && <div className="empty">目前没有任务</div>}
    </div>
  )
}
