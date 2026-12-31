import { Bot, ChevronRight, ClipboardList, FileSpreadsheet, FolderOpen, TrendingUp, Upload, Users } from 'lucide-react'
import { STAGE_NAMES, fmtDateTime, fmtSize, type DashboardData } from '../api'
import { ErrorAlert, LeadTable, Loading, Stat, useApiData } from '../ui'

export default function DashboardPage({ setPage }: { setPage: (page: string) => void }) {
  const { data, loading, error, reload } = useApiData<DashboardData>('/api/dashboard')
  if (loading && !data) return <Loading />
  if (error) return <ErrorAlert error={error} onClose={reload} />
  if (!data) return null
  const d = data
  const stages = STAGE_NAMES
  return (
    <>
      <div className="welcome">
        <div>
          <div className="eyebrow">FOREIGN TRADE OPERATIONS</div>
          <h1>早上好，欢迎回到追光。</h1>
          <p>客户、资料、报价表与报价单，都在一个工作台里管理。</p>
        </div>
        <div className="btnrow">
          <button className="primary" onClick={() => setPage('library')}><Upload size={17} /> 上传资料</button>
          <button className="secondary" onClick={() => setPage('quotes')}><FileSpreadsheet size={17} /> 上传报价表</button>
          <button className="secondary" onClick={() => setPage('agents')}><Bot size={17} /> 创建 Agent 任务</button>
        </div>
      </div>
      <div className="stats">
        <Stat icon={<Users />} label="客户总数" value={d.total_leads ?? '—'} note="CRM 累计客户" />
        <Stat icon={<ClipboardList />} label="询盘" value={d.inquiries_total ?? '—'} note="询盘记录总数" />
        <Stat icon={<TrendingUp />} label="报价单" value={d.quotes_total ?? '—'} note="客户报价单" />
        <Stat icon={<FolderOpen />} label="资料文件" value={d.assets_total ?? '—'} note={`占用 ${fmtSize(d.asset_bytes)}`} />
      </div>
      <div className="two">
        <section className="panel">
          <div className="panelhead">
            <div><h2>客户进展</h2><p>CRM 销售阶段分布</p></div>
            <button className="textbtn" onClick={() => setPage('leads')}>查看客户 <ChevronRight size={15} /></button>
          </div>
          <div className="funnel">
            {Object.entries(stages).map(([k, v]) => (
              <div className="funnelrow" key={k}>
                <span>{v}</span>
                <div className="bar"><i style={{ width: `${Math.min(100, ((d.lead_stages || []).find(x => x.stage === k)?.total || 0) / Math.max(1, d.total_leads || 1) * 100)}%` }} /></div>
                <b>{(d.lead_stages || []).find(x => x.stage === k)?.total || 0}</b>
              </div>
            ))}
          </div>
        </section>
        <section className="panel">
          <div className="panelhead">
            <div><h2>资料与报价</h2><p>先把资料和报价表传上来，报价单就能直接调用</p></div>
            <FileSpreadsheet size={20} />
          </div>
          <div className="dash-list">
            <div className="dash-row"><span>资料文件</span><b>{d.assets_total} 份</b><small>占用 {fmtSize(d.asset_bytes)}</small></div>
            <div className="dash-row"><span>报价表</span><b>{d.price_lists_total} 份</b><small>已解析 {d.price_items_total} 个产品价格行</small></div>
            <div className="dash-row"><span>客户报价单</span><b>{d.quotes_total} 份</b><small>草稿 / 已发送 / 已接受</small></div>
            <div className="dash-row"><span>Agent 任务</span><b>{d.agent_tasks} 项</b><small>{d.pending_approvals} 项待审批（当前未接入真实 AI）</small></div>
          </div>
          <div className="btnrow" style={{ marginTop: 14 }}>
            <button className="secondary" onClick={() => setPage('library')}><Upload size={15} /> 上传资料</button>
            <button className="secondary" onClick={() => setPage('quotes')}><FileSpreadsheet size={15} /> 上传报价表</button>
          </div>
        </section>
      </div>
      <div className="two">
        <section className="panel">
          <div className="panelhead">
            <div><h2>最近客户</h2><p>最新录入的客户资料</p></div>
            <button className="textbtn" onClick={() => setPage('leads')}>进入 CRM <ChevronRight size={15} /></button>
          </div>
          <LeadTable leads={(d.recent_leads || []).slice(0, 5)} />
        </section>
        <section className="panel">
          <div className="panelhead">
            <div><h2>最近上传资料</h2><p>图片、目录、证书、报价表等文件</p></div>
            <button className="textbtn" onClick={() => setPage('library')}>资料图库 <ChevronRight size={15} /></button>
          </div>
          {(d.recent_assets || []).length === 0 ? (
            <div className="empty">还没有上传资料。点击「上传资料」或「上传报价表」开始。</div>
          ) : (
            <div className="dash-list">
              {(d.recent_assets || []).map(a => (
                <div className="dash-row" key={a.id}>
                  <span>{a.title}</span>
                  <b>{a.category}</b>
                  <small>{fmtSize(a.file_size)} · {fmtDateTime(a.created_at)}</small>
                </div>
              ))}
            </div>
          )}
        </section>
      </div>
    </>
  )
}
