import { useState } from 'react'
import { Bot, Plus } from 'lucide-react'
import { AGENT_NAMES, apiJson, type Task } from '../api'
import { ErrorAlert, Loading, TaskList, useApiData } from '../ui'

const AGENT_COPY: Record<string, string> = {
  research: '研究欧洲与澳大利亚市场、竞品案例、关键词与趋势。',
  acquisition: '根据图库案例寻找适配国家、客户类型和获客切入点。',
  crm: '整理询盘、客户需求、跟进计划和回复草稿。',
  trade_ops: '整理报价资料、PI/装箱单草稿并核对信息。',
}

export default function AgentsPage({ onChanged }: { onChanged?: () => void }) {
  const { data, loading, error, setError, reload } = useApiData<Task[]>('/api/agents/tasks')
  const [agentCode, setAgentCode] = useState('research')
  const [title, setTitle] = useState('')
  const [busy, setBusy] = useState(false)
  const tasks = data || []

  async function addTask(e: React.FormEvent) {
    e.preventDefault()
    if (!title.trim()) return
    setBusy(true)
    setError('')
    try {
      await apiJson('/api/agents/tasks', { method: 'POST', body: { agent_code: agentCode, task_type: agentCode, title: title.trim() } })
      setTitle('')
      reload()
      onChanged?.()
    } catch (err: any) {
      setError('创建任务失败：' + (err?.message || ''))
    } finally {
      setBusy(false)
    }
  }

  async function taskAction(id: string, action: 'approve' | 'reject' | 'simulate' | 'revoke') {
    setError('')
    try {
      await apiJson(`/api/agents/tasks/${id}/${action}`, { method: 'POST' })
      reload()
      onChanged?.()
    } catch (err: any) {
      setError(action === 'approve' ? `审批失败：${err?.message || '请稍后重试'}` : `拒绝失败：${err?.message || '请稍后重试'}`)
    }
  }

  return (
    <>
      <div className="pagehead">
        <div>
          <div className="eyebrow">AI TASK ORCHESTRATION</div>
          <h1>AI Agent 中心</h1>
          <p>当前只做任务登记与人工审批；真实 AI 模型调用按你的要求暂不接入。</p>
        </div>
      </div>
      <div className="notice">当前版本未接入真实 AI：这里只登记任务并走人工审批，不会自动生成回复、报价或对外发送。资料与报价表整理好后，下一步可再接入模型执行。</div>
      <div className="agentcards">
        {Object.entries(AGENT_NAMES).map(([k, v], i) => (
          <div className="panel agentcard" key={k}>
            <div className="agenticon big">{['⌕', '◎', '▤', '⇧'][i]}</div>
            <h3>{v}</h3>
            <p>{AGENT_COPY[k]}</p>
            <span className="tag">仅登记任务</span>
          </div>
        ))}
      </div>
      <section className="panel">
        <div className="panelhead">
          <div><h2>创建任务</h2><p>任务创建后进入待审批，不会自动执行</p></div>
        </div>
        <form className="taskform" onSubmit={addTask}>
          <label>选择 Agent
            <select value={agentCode} onChange={e => setAgentCode(e.target.value)}>
              {Object.entries(AGENT_NAMES).map(([k, v]) => <option value={k} key={k}>{v}</option>)}
            </select>
          </label>
          <label>任务名称
            <input required placeholder="例如：研究澳大利亚别墅灯光设计事务所" value={title} onChange={e => setTitle(e.target.value)} />
          </label>
          <button className="primary" disabled={busy}><Plus size={16} /> 创建任务</button>
        </form>
      </section>
      <ErrorAlert error={error} onClose={() => setError('')} />
      {loading && !data ? <Loading /> : (
        <section className="panel">
          <div className="panelhead"><h2>任务列表</h2><span>{tasks.length} 项</span></div>
          <TaskList tasks={tasks} action={taskAction} />
        </section>
      )}
    </>
  )
}
