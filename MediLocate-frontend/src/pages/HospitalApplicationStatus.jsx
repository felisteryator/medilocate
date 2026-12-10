import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { replaceApplicationDocument, trackHospitalApplication } from '../services/hospitalOnboarding.js'

const REPLACEMENT_TYPES = [
  ['REGISTRATION_CERTIFICATE', 'Registration certificate'], ['CURRENT_OPERATING_LICENSE', 'Current operating licence'],
  ['LEGAL_ENTITY_PROOF', 'Legal identity document'], ['APPLICANT_ID', 'Applicant ID or passport'],
  ['APPLICANT_AUTHORIZATION', 'Applicant authorization'], ['SANITATION_REPORT', 'Sanitation report'],
  ['APPLICANT_PHOTO', 'Applicant photograph'], ['DIRECTORS_IDS', 'Director or trustee IDs'],
  ['COMPANY_CR12', 'Company CR12'], ['PERSONNEL_QUALIFICATIONS', 'Personnel qualifications'],
  ['PERSONNEL_REGISTRATION_LICENSES', 'Personnel licences'], ['OFFICER_IN_CHARGE_STATUS', 'Officer in charge status'],
  ['PERSONNEL_EMPLOYMENT_EVIDENCE', 'Personnel employment evidence'], ['ENVIRONMENTAL_COMPLIANCE', 'Environmental compliance'],
  ['MEDICAL_WASTE_CONTRACT', 'Medical waste contract'], ['EQUIPMENT_LIST', 'Equipment list'],
  ['DATA_CONTROLLER_CERTIFICATE', 'Data controller certificate'], ['APPROVED_ARCHITECTURAL_PLAN', 'Approved architectural plan'],
]

const STATUS_LABELS = {
  SUBMITTED: 'Submitted', UNDER_REVIEW: 'Under review',
  ADDITIONAL_INFORMATION_REQUIRED: 'Additional information required', APPROVED: 'Approved', REJECTED: 'Rejected',
  PENDING: 'Pending review', VERIFIED: 'Verified', REPLACEMENT_REQUIRED: 'Replacement required',
}

function HospitalApplicationStatus() {
  const [query] = useSearchParams()
  const [reference, setReference] = useState(query.get('reference') || '')
  const [accessCode, setAccessCode] = useState('')
  const [application, setApplication] = useState(null)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [loading, setLoading] = useState(false)
  const [replacement, setReplacement] = useState({ type: '', file: null })

  async function lookup(event) {
    event.preventDefault()
    setLoading(true); setError(''); setNotice('')
    try { setApplication(await trackHospitalApplication(reference, accessCode)) }
    catch (lookupError) { setError(lookupError.message || 'Application details could not be loaded.') }
    finally { setLoading(false) }
  }

  async function submitReplacement(event) {
    event.preventDefault()
    setError(''); setNotice('')
    if (!replacement.type || !replacement.file) { setError('Choose the requested document type and file.'); return }
    setLoading(true)
    try {
      await replaceApplicationDocument(application.reference, accessCode, replacement.type, replacement.file)
      setNotice('Your document has been received. The application status has been refreshed.')
      setReplacement({ type: '', file: null })
      setApplication(await trackHospitalApplication(reference, accessCode))
    } catch (uploadError) { setError(uploadError.message || 'The document could not be uploaded.') }
    finally { setLoading(false) }
  }

  const documents = Object.entries(application?.documents || {}).flatMap(([, values]) => values)
  const replacementOptions = documents.filter((document) => ['REPLACEMENT_REQUIRED', 'REJECTED'].includes(document.review_status))
  return (
    <section className="account-page">
      <div className="account-card account-card--wide application-status-card">
        <Link className="back-link" to="/">← Back to MediLocate</Link>
        <p className="eyebrow">Application tracking</p><h1>Check your application</h1>
        {!application ? <form className="account-form" onSubmit={lookup}>
          <p className="account-intro">Enter the reference number and private access code sent to the authorized applicant.</p>
          <label>Application reference<input required value={reference} onChange={(event) => setReference(event.target.value)} /></label>
          <label>Private access code<input required type="password" autoComplete="off" value={accessCode} onChange={(event) => setAccessCode(event.target.value)} /></label>
          {error && <p className="account-error" role="alert">{error}</p>}
          <button type="submit" disabled={loading}>{loading ? 'Checking…' : 'Check application'}</button>
        </form> : <div className="application-status-result">
          <div className="application-status-heading"><div><span>Reference</span><strong>{application.reference}</strong></div><span className={`application-status-badge application-status-badge--${application.status.toLowerCase()}`}>{STATUS_LABELS[application.status]}</span></div>
          <h2>{application.facility_name}</h2><p>Submitted {new Date(application.created_at).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' })}</p>
          {application.additional_information_message && <div className="application-review-message"><strong>Information requested</strong><p>{application.additional_information_message}</p></div>}
          {application.decision_notes && <div className="application-review-message"><strong>Reviewer decision</strong><p>{application.decision_notes}</p></div>}
          <section><h3>Document review</h3>{documents.length ? <ul className="application-status-documents">{documents.map((document, index) => <li key={`${document.document_type}-${index}`}><div><strong>{document.label}</strong><span>{STATUS_LABELS[document.review_status] || document.review_status}</span></div>{document.review_comment && <p>{document.review_comment}</p>}</li>)}</ul> : <p>No documents are attached.</p>}</section>
          {application.status === 'ADDITIONAL_INFORMATION_REQUIRED' && <form className="account-form application-replacement-form" onSubmit={submitReplacement}>
            <h3>Send requested information or a replacement</h3>
            <label>Document type<select required value={replacement.type} onChange={(event) => setReplacement((current) => ({ ...current, type: event.target.value }))}><option value="">Select document</option>{(replacementOptions.length ? replacementOptions.map((document) => [document.document_type, document.label]) : REPLACEMENT_TYPES).map(([type, label], index) => <option key={`${type}-${index}`} value={type}>{label}</option>)}</select></label>
            <label>Replacement file<input required type="file" accept=".pdf,.png,.jpg,.jpeg,application/pdf,image/png,image/jpeg" onChange={(event) => setReplacement((current) => ({ ...current, file: event.target.files?.[0] || null }))} /></label>
            <button type="submit" disabled={loading}>{loading ? 'Uploading…' : 'Upload document'}</button>
          </form>}
          {notice && <p className="admin-success" role="status">{notice}</p>}{error && <p className="account-error" role="alert">{error}</p>}
          <button className="text-button application-new-search" type="button" onClick={() => { setApplication(null); setAccessCode(''); setError('') }}>Check another application</button>
        </div>}
      </div>
    </section>
  )
}

export default HospitalApplicationStatus
