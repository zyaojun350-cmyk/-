import { useCallback, useEffect, useState } from 'react'
import {
  BarChart3, Bot, CheckSquare, ChevronRight, ClipboardList, FileSpreadsheet, FolderOpen, LayoutDashboard,
  LogOut, Megaphone, Menu, RefreshCw, Users,
} from 'lucide-react'
import { UNAUTHORIZED_EVENT, apiJson, clearToken, getToken, setToken, type Task } from './api'
import LoginPage from './Login'
import DashboardPage from './pages/Dashboard'
import LeadsPage from './pages/Leads'
import InquiriesPage from './pages/Inquiries'
import QuotesPage from './pages/Quotes'
import AgentsPage from './pages/Agents'
import ApprovalsPage from './pages/Approvals'
import LibraryPage from './pages/Library'
import MarketingPage from './pages/Marketing'
import AnalyticsPage from './pages/Analytics'

const NAV: { id: string; label: string; Icon: any }[] = [
  { id: 'dashboard', label: '工作台总览', Icon: LayoutDashboard },
  { id: 'leads', label: '客户 CRM', Icon: Users },
  { id: 'inquiries', label: '询盘管理', Icon: ClipboardList },
  { id: 'quotes', label: '报价管理', Icon: FileSpreadsheet },
  { id: 'agents', label: 'AI Agent 中心', Icon: Bot },
  { id: 'approvals', label: '审批中心', Icon: CheckSquare },
  { id: 'library', label: '资料图库', Icon: FolderOpen },
  { id: 'marketing', label: '营销管理', Icon: Megaphone },
  { id: 'analytics', label: '数据分析', Icon: BarChart3 },
]

export default function App() {
  const [menu,setMenu]=useState(false)
  const [token, setTokenState] = useState(getToken())
  const [username, setUsername] = useState('')
  const [page, setPage] = useState('dashboard')
  const [pending, setPending] = useState(0)
  const [reloadKey, setReloadKey] = useState(0)

  useEffect(() => {
    const onUnauthorized = () => { setTokenState(''); setUsername('') }
    window.addEventListener(UNAUTHORIZED_EVENT, onUnauthorized)
    return () => window.removeEventListener(UNAUTHORIZED_EVENT, onUnauthorized)
  }, [])

  const refreshPending = useCallback(() => {
    if (!getToken()) return
    apiJson<Task[]>('/api/agents/tasks')
      .then(tasks => setPending((tasks || []).filter(t => t.status === 'needs_approval').length))
      .catch(() => {})
  }, [])

  useEffect(() => {
    if (!token) return
    apiJson<{ username: string }>('/api/auth/me').then(res => setUsername(res.username)).catch(() => {})
  }, [token])

  useEffect(() => {
    if (token) refreshPending()
  }, [token, page, reloadKey, refreshPending])

  function handleLogin(newToken: string, user: string) {
    setToken(newToken)
    setTokenState(newToken)
    setUsername(user)
    setPage('dashboard')
  }

  function logout() {
    clearToken()
    setTokenState('')
    setUsername('')
    setPending(0)
    setPage('dashboard')
  }

  if (!token) return <LoginPage onLogin={handleLogin} />

  function renderPage() {
    switch (page) {
      case 'leads': return <LeadsPage />
      case 'inquiries': return <InquiriesPage />
      case 'quotes': return <QuotesPage />
      case 'agents': return <AgentsPage onChanged={refreshPending} />
      case 'approvals': return <ApprovalsPage onChanged={refreshPending} />
      case 'library': return <LibraryPage setPage={setPage} />
      case 'marketing': return <MarketingPage />
      case 'analytics': return <AnalyticsPage />
      default: return <DashboardPage setPage={setPage} />
    }
  }

  const current = NAV.find(n => n.id === page)

  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand"><div className="brandmark">追</div><div><b>追光</b><small>AI 外贸管理系统</small></div></div>
        <div className="workspace">WORKSPACE <span>业务工作区</span></div>
        <nav>
          {NAV.map(({ id, label, Icon }) => (
            <button key={id} className={page === id ? 'active' : ''} onClick={() => setPage(id)}>
              <Icon size={18} />{label}{id === 'approvals' && pending > 0 ? <em>{pending}</em> : null}
            </button>
          ))}
        </nav>
        <div className="sidebottom">
          <div className="market"><GlobeIcon /><div><b>目标市场</b><small>欧洲 · 澳大利亚</small></div></div>
          <div className="profile">
            <div className="avatar">U</div>
            <div><b>{username || '管理员'}</b><small>已登录管理账号</small></div>
            <button className="logoutbtn" onClick={logout} title="退出登录"><LogOut size={16} /></button>
          </div>
        </div>
      </aside>
      <main className="main">
        <header>
          <button className="mobileMenu" aria-label="导航" aria-expanded={menu} onClick={()=>setMenu(!menu)}><Menu /></button>
          {menu && <div className="mobileChoices">
            {NAV.map(n=><button key={n.id} onClick={()=>{setPage(n.id);setMenu(false)}}>{n.label}</button>)}
            <button onClick={()=>{setMenu(false);logout()}}>退出登录</button>
          </div>}
          <div className="crumb">追光工作台 <ChevronRight size={14} /> <b>{current?.label}</b></div>
          <div className="headright">
            <span className="secure">● 管理员已登录</span>
            <button className="iconbtn" title="刷新当前页" onClick={() => { setReloadKey(k => k + 1); refreshPending() }}><RefreshCw size={17} /></button>
          </div>
        </header>
        <div className="content" key={`${page}:${reloadKey}`}>{renderPage()}</div>
        <footer>追光 · AI 外贸管理系统 <span>V1.4 深色界面版 · 当前未接入真实 AI 执行</span></footer>
      </main>
    </div>
  )
}

function GlobeIcon() {
  return <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="10" /><path d="M2 12h20M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z" /></svg>
}
