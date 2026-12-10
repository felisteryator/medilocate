import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { confirmPasswordReset } from '../services/authService.js'

function ResetPassword() {
  const [params] = useSearchParams()
  const uid = params.get('uid') || ''
  const token = params.get('token') || ''
  const [password, setPassword] = useState('')
  const [confirmation, setConfirmation] = useState('')
  const [error, setError] = useState('')
  const [success, setSuccess] = useState(false)
  const [loading, setLoading] = useState(false)

  async function submit(event) {
    event.preventDefault()
    setError('')
    if (password !== confirmation) {
      setError('The passwords do not match.')
      return
    }
    setLoading(true)
    try {
      await confirmPasswordReset(uid, token, password, confirmation)
      setSuccess(true)
    } catch (resetError) {
      setError(resetError.message || 'This reset link may be invalid or expired.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <section className="account-page"><div className="account-card">
      <Link className="back-link" to="/login">← Back to sign in</Link>
      <p className="eyebrow">Account recovery</p><h1>Choose a new password</h1>
      {success ? <div className="account-success" role="status"><strong>Your password has been changed.</strong><Link className="account-button-link" to="/login">Sign in with your new password</Link></div> : !uid || !token ? <div className="account-success"><p>This reset link is missing details. Request a new password reset link to continue.</p><Link className="account-button-link" to="/forgot-password">Request a reset link</Link></div> : <form className="account-form" onSubmit={submit}>
        <label>New password<input autoComplete="new-password" minLength={8} required type="password" value={password} onChange={(event) => setPassword(event.target.value)} /></label>
        <label>Confirm new password<input autoComplete="new-password" minLength={8} required type="password" value={confirmation} onChange={(event) => setConfirmation(event.target.value)} /></label>
        {error && <p className="account-error" role="alert">{error}</p>}
        <button type="submit" disabled={loading}>{loading ? 'Updating…' : 'Update password'}</button>
      </form>}
    </div></section>
  )
}

export default ResetPassword
