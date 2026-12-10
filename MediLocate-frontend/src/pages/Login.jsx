import { useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext.js'

function Login() {
  const { login, session } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function handleSubmit(event) {
    event.preventDefault()
    setError('')
    setLoading(true)
    try {
      const user = await login(username.trim(), password)
      navigate(user.role === 'HOSPITAL_ADMIN' ? '/hospital-admin' : user.role === 'SYSTEM_ADMIN' ? '/system-admin' : '/', { replace: true })
    } catch (loginError) {
      setError(loginError.message || 'Sign in failed. Check your details and try again.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <section className="account-page">
      <div className="account-card">
        <Link className="back-link" to="/">← Back to MediLocate</Link>
        <p className="eyebrow">Administrator sign in</p>
        <h1>Welcome back</h1>
        <p className="account-intro">Sign in to open your administrator dashboard.</p>
        {location.state?.message && <p className="admin-success" role="status">{location.state.message}</p>}
        {session ? (
          <div className="account-success" role="status">
            <strong>You’re signed in as {session.username}.</strong>
            <p>Your session is active in this browser tab. Hospital management tools will be available in the dashboard.</p>
          </div>
        ) : (
          <form className="account-form" onSubmit={handleSubmit}>
            <label>Username<input autoComplete="username" required value={username} onChange={(event) => setUsername(event.target.value)} /></label>
            <label>Password<input autoComplete="current-password" required type="password" value={password} onChange={(event) => setPassword(event.target.value)} /></label>
            {error && <p className="account-error" role="alert">{error}</p>}
            <button type="submit" disabled={loading}>{loading ? 'Signing in…' : 'Sign in'}</button>
          </form>
        )}
        {!session && <div className="account-recovery-links"><Link to="/forgot-password">Forgot password?</Link></div>}
        <p className="account-switch">Hospital representatives: <Link to="/partner-with-medilocate">learn about partnering with MediLocate</Link>.</p>
      </div>
    </section>
  )
}

export default Login
