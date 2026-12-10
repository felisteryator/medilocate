import { useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { activateHospitalInvitation } from '../services/hospitalOnboarding.js'

function ActivateHospitalAdmin() {
  const [params] = useSearchParams()
  const navigate = useNavigate()
  const [values, setValues] = useState({ username: '', password: '', password_confirm: '' })
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const token = params.get('token') || ''

  function update(event) { setValues((current) => ({ ...current, [event.target.name]: event.target.value })) }

  async function submit(event) {
    event.preventDefault(); setError(''); setLoading(true)
    try {
      await activateHospitalInvitation({ token, ...values })
      navigate('/login', { replace: true, state: { message: 'Your hospital administrator account is active. Sign in to continue.' } })
    } catch (activationError) { setError(activationError.message || 'The invitation could not be activated.') }
    finally { setLoading(false) }
  }

  return <section className="account-page"><div className="account-card">
    <Link className="back-link" to="/">← Back to MediLocate</Link>
    <p className="eyebrow">Hospital administrator invitation</p><h1>Activate your account</h1>
    <p className="account-intro">Set a username and password for the approved hospital account assigned to this invitation. The link can only be used once and expires after seven days.</p>
    {!token ? <p className="account-error" role="alert">This invitation link is missing its activation token. Open the complete link from your invitation email.</p> : <form className="account-form" onSubmit={submit}>
      <label>Username<input autoComplete="username" required maxLength="150" name="username" value={values.username} onChange={update} /></label>
      <label>Password<input autoComplete="new-password" required type="password" name="password" value={values.password} onChange={update} /></label>
      <label>Confirm password<input autoComplete="new-password" required type="password" name="password_confirm" value={values.password_confirm} onChange={update} /></label>
      {error && <p className="account-error" role="alert">{error}</p>}
      <button type="submit" disabled={loading}>{loading ? 'Activating…' : 'Activate account'}</button>
    </form>}
  </div></section>
}

export default ActivateHospitalAdmin
