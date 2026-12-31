import { apiJson, type Task } from '../api'
import { ErrorAlert, Loading, TaskList, useApiData } from '../ui'

export default function ApprovalsPage({ onChanged }: { onChanged?: () => void }) {
  const { data, loading, error, setError, reload } = useApiData<Task[]>('/api/agents/tasks')
  const pending = (data || []).filter(t => t.status === 'needs_approval')

  async function taskAction(id: string, action: 'approve' | 'reject' | 'simulate' | 'revoke') {
    setError('')
    try {
      await apiJson(`/api/agents/tasks/${id}/${action}`, { method: 'POST' })
      reload()
      onChanged?.()
    } catch (err: any) {
      setError(action === 'approve' ? `审批失败：${err?.message || '任务状态已变化或服务异常。'}` : `拒绝失败：${err?.message || '任务状态已变化或服务异常。'}`)
    }
  }

  return (
    <>
      <div className="pagehead">
        <div>
          <div className="eyebrow">HUMAN IN THE LOOP</div>
          <h1>审批中心</h1>
          <p>所有重要对外动作由你把关。</p>
        </div>
      </div>
      <div className="notice">当前任务只做内部状态流转：批准不会自动发邮件、发消息或执行真实 AI 任务。</div>
      <ErrorAlert error={error} onClose={() => setError('')} />
      {loading && !data ? <Loading /> : (
        <section className="panel">
          <div className="panelhead">
            <div><h2>审批与模拟记录</h2><p>批准只代表内部任务通过，不会自动向客户发送内容。</p></div>
            <span className="tag">{pending.length} 待处理</span>
          </div>
          <TaskList tasks={data || []} action={taskAction} />
        </section>
      )}
    </>
  )
}
