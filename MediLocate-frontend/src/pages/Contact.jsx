import { useState } from 'react'
import { Link } from 'react-router-dom'
import { sendContactInquiry } from '../services/contact.js'

const initialValues = { name: '', email: '', subject: '', message: '' }

function Contact() {
  const [values, setValues] = useState(initialValues)
  const [error, setError] = useState('')
  const [sent, setSent] = useState(false)
  const [loading, setLoading] = useState(false)

  function updateField(event) {
    setValues((current) => ({ ...current, [event.target.name]: event.target.value }))
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setError('')
    setLoading(true)
    try {
      await sendContactInquiry(values)
      setSent(true)
      setValues(initialValues)
    } catch (submitError) {
      setError(submitError.message || 'Your message could not be sent. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="contact-page">
      <div className="contact-intro">
        <Link className="back-link" to="/">← Back to MediLocate</Link>
        <p className="eyebrow">Contact us</p>
        <h1>How can we help?</h1>
        <p>Send a question, suggestion, or report about information on MediLocate.</p>
        <div className="contact-note"><span aria-hidden="true">✳</span><p>For urgent medical care, contact a hospital or local emergency service directly. MediLocate is an information directory.</p></div>
      </div>
      <section className="contact-form-card" aria-labelledby="contact-form-title">
        <h2 id="contact-form-title">Send us a message</h2>
        {sent && <p className="contact-success" role="status">Thank you. Your inquiry has been received.</p>}
        <form className="account-form" onSubmit={handleSubmit}>
          <label>Your name<input autoComplete="name" name="name" maxLength={120} required value={values.name} onChange={updateField} /></label>
          <label>Email address<input autoComplete="email" name="email" type="email" maxLength={254} required value={values.email} onChange={updateField} /></label>
          <label>Subject<input name="subject" maxLength={180} required value={values.subject} onChange={updateField} /></label>
          <label>Message<textarea name="message" maxLength={5000} required rows={6} value={values.message} onChange={updateField} /></label>
          {error && <p className="account-error" role="alert">{error}</p>}
          <button type="submit" disabled={loading}>{loading ? 'Sending…' : 'Send message'}</button>
        </form>
      </section>
    </div>
  )
}

export default Contact
