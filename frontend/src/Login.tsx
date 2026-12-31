import { useState } from 'react'
import { ArrowRight, Lock } from 'lucide-react'
import { apiJson } from './api'

export default function LoginPage({ onLogin }: { onLogin: (token: string, username: string) => void }) {
  const [username, setUsername] = useState('admin')
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function submit(e: React.FormEvent) {
    e.preventDefault()
    setBusy(true)
    setError('')
    try {
      const res = await apiJson<{ token: string; username: string }>('/api/auth/login', { method: 'POST', body: { username, password } })
      onLogin(res.token, res.username)
    } catch (err: any) {
      setError(err?.message || '登录失败，请检查用户名和密码')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="login-page">
      <form className="login-card" onSubmit={submit}>
        <div className="login-brand"><div className="brandmark">追</div><div><b>追光</b><small>AI 外贸管理系统</small></div></div>
        <h1>登录工作台</h1>
        <p>资料、报价表与客户数据只对管理员账号开放。</p>
        {error && <div className="form-error">{error}</div>}
        <div className="formrow">
          <label>管理员账号</label>
          <input value={username} onChange={e => setUsername(e.target.value)} autoComplete="username" required />
        </div>
        <div className="formrow">
          <label>密码</label>
          <input type="password" value={password} onChange={e => setPassword(e.target.value)} autoComplete="current-password" placeholder="请输入管理员密码" required />
        </div>
        <button className="primary login-btn" type="submit" disabled={busy}>
          {busy ? '登录中…' : <><Lock size={15} /> 登录 <ArrowRight size={15} /></>}
        </button>
        <div className="login-note">账号密码由部署环境变量 <code>ADMIN_USERNAME</code> / <code>ADMIN_PASSWORD</code> 设置；如忘记，可在 Render 控制台修改后重新部署。</div>
      </form>
    </div>
  )
}
