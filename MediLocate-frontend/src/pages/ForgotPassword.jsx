import { useState } from 'react'
import { Link } from 'react-router-dom'
import { requestPasswordReset } from '../services/authService.js'

function ForgotPassword() {
  const [email, setEmail] = useState('')
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function submit(event) {
    event.preventDefault()
    setLoading(true)
    setError('')
    try {
      const result = await requestPasswordReset(email.trim())
      setMessage(result.detail || 'If an account exists for that email, reset instructions have been sent.')
    } catch (requestError) {
      setError(requestError.message || 'The reset request could not be sent. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <section className="account-page"><div className="account-card">
      <Link className="back-link" to="/login">← Back to sign in</Link>
      <p className="eyebrow">Account recovery</p><h1>Reset your password</h1>
      <p className="account-intro">Enter the email address on your account. We’ll provide reset instructions if an account matches.</p>
      {message ? <p className="account-success" role="status">{message}<span>For local development, check the Django terminal for the reset link.</span></p> : <form className="account-form" onSubmit={submit}>
        <label>Email address<input autoComplete="email" required type="email" value={email} onChange={(event) => setEmail(event.target.value)} /></label>
        {error && <p className="account-error" role="alert">{error}</p>}
        <button type="submit" disabled={loading}>{loading ? 'Sending…' : 'Send reset instructions'}</button>
      </form>}
    </div></section>
  )
}

export default ForgotPassword
