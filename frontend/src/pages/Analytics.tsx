import { BarChart3, ClipboardList, FolderOpen, TrendingUp, Users } from 'lucide-react'
import {
  INQUIRY_STATUS_NAMES, MARKETING_STATUS_NAMES, QUOTE_STATUS_NAMES, STAGE_NAMES, TASK_STATUS_NAMES,
  fmtMoney, fmtSize, type AnalyticsData, type NameCount,
} from '../api'
import { ErrorAlert, Loading, Stat, useApiData } from '../ui'

function BarList({ rows, labels, empty = '暂无数据' }: { rows: NameCount[]; labels?: Record<string, string>; empty?: string }) {
  const data = rows || []
  const total = data.reduce((sum, r) => sum + Number(r.total || 0), 0)
  if (data.length === 0) return <div className="empty">{empty}</div>
  return (
    <div className="funnel">
      {data.map(r => (
        <div className="funnelrow" key={r.label}>
          <span>{(labels && labels[r.label]) || r.label}</span>
          <div className="bar"><i style={{ width: `${Math.min(100, total ? r.total / total * 100 : 0)}%` }} /></div>
          <b>{r.total}</b>
        </div>
      ))}
    </div>
  )
}

export default function AnalyticsPage() {
  const { data, loading, error, reload } = useApiData<AnalyticsData>('/api/analytics')
  if (loading && !data) return <Loading />
  if (error) return <ErrorAlert error={error} onClose={reload} />
  if (!data) return null
  const d = data
  const quoteTotal = (d.quotes_by_currency || []).map(q=>fmtMoney(q.total,q.label)).join(' · ') || '暂无报价'
  return (
    <>
      <div className="pagehead">
        <div>
          <div className="eyebrow">BUSINESS INTELLIGENCE</div>
          <h1>数据分析</h1>
          <p>以下统计全部来自系统里的真实数据：客户、询盘、报价单、资料和营销计划。</p>
        </div>
      </div>
      <div className="stats">
        <Stat icon={<Users />} label="客户" value={d.leads_total} note="CRM 客户总数" />
        <Stat icon={<ClipboardList />} label="询盘" value={d.inquiries_total} note="询盘记录数" />
        <Stat icon={<TrendingUp />} label="报价单" value={d.quotes_total} note={`${quoteTotal}`} />
        <Stat icon={<FolderOpen />} label="资料文件" value={d.assets_total} note={`占用 ${fmtSize(d.asset_bytes)}`} />
      </div>
      <section className="panel">
        <h2>来源成交率</h2><p>按询盘记录计算，成交数 ÷ 询盘数</p>
        {d.sources?.length ? d.sources.map(s=><p key={s.source}>{s.source} · {s.won} / {s.total} · <b>{s.rate}%</b></p>):'暂无数据'}
      </section>
      <div className="two">
        <section className="panel">
          <div className="panelhead"><div><h2>客户阶段分布</h2><p>CRM 销售阶段</p></div></div>
          <BarList rows={d.leads_by_stage} labels={STAGE_NAMES} empty="暂无客户" />
        </section>
        <section className="panel">
          <div className="panelhead"><div><h2>客户国家 / 地区</h2><p>Top 10</p></div></div>
          <BarList rows={d.leads_by_country} empty="暂无客户国家数据" />
        </section>
      </div>
      <div className="two">
        <section className="panel">
          <div className="panelhead"><div><h2>询盘状态</h2><p>共 {d.inquiries_total} 条询盘</p></div></div>
          <BarList rows={d.inquiries_by_status} labels={INQUIRY_STATUS_NAMES} empty="暂无询盘" />
        </section>
        <section className="panel">
          <div className="panelhead"><div><h2>报价单状态</h2><p>共 {d.quotes_total} 份报价单</p></div></div>
          <BarList rows={d.quotes_by_status} labels={QUOTE_STATUS_NAMES} empty="暂无报价单" />
        </section>
      </div>
      <div className="two">
        <section className="panel">
          <div className="panelhead"><div><h2>报价金额（按币种）</h2><p>报价单合计金额</p></div><TrendingUp size={20} /></div>
          {(d.quotes_by_currency || []).length === 0 ? <div className="empty">暂无报价金额</div> : (
            <div className="dash-list">
              {(d.quotes_by_currency || []).map(q => (
                <div className="dash-row" key={q.label}><span>{q.label}</span><b>{fmtMoney(q.total, q.label)}</b><small>{q.count} 份报价单</small></div>
              ))}
            </div>
          )}
        </section>
        <section className="panel">
          <div className="panelhead"><div><h2>资料分类</h2><p>{d.price_lists_total} 份报价表 · {d.price_items_total} 行产品价格</p></div><FolderOpen size={20} /></div>
          {(d.assets_by_category || []).length === 0 ? <div className="empty">暂无资料</div> : (
            <div className="dash-list">
              {(d.assets_by_category || []).map(c => (
                <div className="dash-row" key={c.label}><span>{c.label}</span><b>{c.total} 个</b><small>{fmtSize(c.bytes)}</small></div>
              ))}
            </div>
          )}
        </section>
      </div>
      <div className="two">
        <section className="panel">
          <div className="panelhead"><div><h2>营销计划状态</h2><p>共 {d.marketing_total} 条</p></div></div>
          <BarList rows={d.marketing_by_status} labels={MARKETING_STATUS_NAMES} empty="暂无营销计划" />
        </section>
        <section className="panel">
          <div className="panelhead"><div><h2>Agent 任务状态</h2><p>仅任务登记，未接入真实 AI 执行</p></div><BarChart3 size={20} /></div>
          <BarList rows={d.agents_by_status} labels={TASK_STATUS_NAMES} empty="暂无 Agent 任务" />
        </section>
      </div>
    </>
  )
}
