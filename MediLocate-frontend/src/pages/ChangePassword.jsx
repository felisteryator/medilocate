import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../context/AuthContext.js'
import { adminRequest } from '../services/hospitalAdmin.js'

function ChangePassword() {
  const { session, updateSession } = useAuth()
  const [values, setValues] = useState({ current_password: '', new_password: '', new_password_confirm: '' })
  const [error, setError] = useState('')
  const [success, setSuccess] = useState(false)
  const [loading, setLoading] = useState(false)

  function update(event) {
    setValues((current) => ({ ...current, [event.target.name]: event.target.value }))
  }

  async function submit(event) {
    event.preventDefault()
    setError('')
    setSuccess(false)
    if (values.new_password !== values.new_password_confirm) {
      setError('The new passwords do not match.')
      return
    }
    setLoading(true)
    try {
      await adminRequest('/accounts/password/change/', {
        session,
        updateSession,
        method: 'POST',
        body: {
          current_password: values.current_password,
          new_password: values.new_password,
          new_password_confirm: values.new_password_confirm,
        },
      })
      setSuccess(true)
      setValues({ current_password: '', new_password: '', new_password_confirm: '' })
    } catch (changeError) {
      setError(changeError.message || 'Your password could not be changed.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <section className="account-page"><div className="account-card">
      <Link className="back-link" to={session.user?.role === 'SYSTEM_ADMIN' ? '/system-admin' : '/hospital-admin'}>← Back to dashboard</Link>
      <p className="eyebrow">Account security</p><h1>Change your password</h1>
      {success && <p className="account-success" role="status">Your password has been changed.</p>}
      <form className="account-form" onSubmit={submit}>
        <label>Current password<input autoComplete="current-password" name="current_password" required type="password" value={values.current_password} onChange={update} /></label>
        <label>New password<input autoComplete="new-password" name="new_password" minLength={8} required type="password" value={values.new_password} onChange={update} /></label>
        <label>Confirm new password<input autoComplete="new-password" name="new_password_confirm" minLength={8} required type="password" value={values.new_password_confirm} onChange={update} /></label>
        {error && <p className="account-error" role="alert">{error}</p>}
        <button type="submit" disabled={loading}>{loading ? 'Updating…' : 'Change password'}</button>
      </form>
    </div></section>
  )
}

export default ChangePassword
