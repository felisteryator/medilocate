import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../context/AuthContext.js'

function Navbar() {
  const { session, logout } = useAuth()
  const [logoutError, setLogoutError] = useState('')

  async function handleLogout() {
    setLogoutError('')
    try {
      await logout()
    } catch {
      setLogoutError('Your local session ended, but the server could not confirm sign out.')
    }
  }

  return (
    <header className="site-header">
      <Link className="brand" to="/" aria-label="MediLocate home">
        <span className="brand-mark" aria-hidden="true">+</span><span>Medi<span>Locate</span></span>
      </Link>
      <nav aria-label="Main navigation">
        <Link className="nav-current" to="/#hospitals">Find a hospital</Link>
        <Link to="/#how-it-works">How it works</Link>
        <Link to="/about">About</Link>
        <Link to="/contact">Contact</Link>
      </nav>
      {!session && <Link className="header-action" to="/partner-with-medilocate">Partner with MediLocate <span aria-hidden="true">↗</span></Link>}
      <div className="header-account">
        {session ? <>
          {session.user?.role === 'HOSPITAL_ADMIN' && <Link className="header-dashboard-link" to="/hospital-admin">Dashboard</Link>}
          {session.user?.role === 'SYSTEM_ADMIN' && <Link className="header-dashboard-link" to="/system-admin">System dashboard</Link>}
          <Link className="header-dashboard-link" to="/change-password">Change password</Link>
          <span className="header-user">{session.username}</span>
          <button className="header-action" type="button" onClick={handleLogout}>Sign out</button>
        </> : null}
        {logoutError && <span className="header-logout-error" role="status">{logoutError}</span>}
      </div>
    </header>
  )
}

export default Navbar
