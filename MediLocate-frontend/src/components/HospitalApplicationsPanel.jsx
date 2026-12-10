import { useEffect, useState } from 'react'
import {
  approveHospitalApplication,
  downloadApplicationDocument,
  getHospitalApplication,
  inviteHospitalAdmin,
  listHospitalApplications,
  recordRegulatoryCheck,
  reviewApplicationDocument,
  updateApplicationStatus,
} from '../services/hospitalOnboarding.js'
import LoadingSpinner from './LoadingSpinner.jsx'

const STATUSES = [
  ['SUBMITTED', 'Submitted'], ['UNDER_REVIEW', 'Under review'],
  ['ADDITIONAL_INFORMATION_REQUIRED', 'Additional information required'], ['APPROVED', 'Approved'], ['REJECTED', 'Rejected'],
]

function HospitalApplicationsPanel({ session }) {
  const [applications, setApplications] = useState([])
  const [selectedId, setSelectedId] = useState(null)
  const [detail, setDetail] = useState(null)
  const [loading, setLoading] = useState(true)
  const [working, setWorking] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [decisionMessage, setDecisionMessage] = useState('')
  const [regulator, setRegulator] = useState({ method: '', reference: '', notes: '' })
  const [documentComments, setDocumentComments] = useState({})

  async function refreshList(preferredId = selectedId) {
    const items = await listHospitalApplications(session)
    setApplications(items)
    const nextId = items.some((item) => item.id === preferredId) ? preferredId : items[0]?.id || null
    setSelectedId(nextId)
    if (nextId) await refreshDetail(nextId)
    else setDetail(null)
  }

  async function refreshDetail(id = selectedId) {
    if (!id) return
    const item = await getHospitalApplication(id, session)
    setDetail(item)
    setRegulator({ method: item.regulatory_check_method || '', reference: item.regulatory_check_reference || '', notes: item.regulatory_check_notes || '' })
  }

  useEffect(() => {
    let active = true
    listHospitalApplications(session)
      .then(async (items) => {
        if (!active) return
        setApplications(items)
        const firstId = items[0]?.id || null
        setSelectedId(firstId)
        if (firstId) setDetail(await getHospitalApplication(firstId, session))
      })
      .catch((loadError) => { if (active) setError(loadError.message || 'Applications could not be loaded.') })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [session])

  async function perform(action, successMessage) {
    setError(''); setNotice(''); setWorking(true)
    try {
      await action()
      setNotice(successMessage)
      await refreshList(selectedId)
    } catch (actionError) { setError(actionError.message || 'The action could not be completed.') }
    finally { setWorking(false) }
  }

  async function selectApplication(id) {
    setSelectedId(id); setError(''); setNotice('')
    try { await refreshDetail(id) }
    catch (loadError) { setError(loadError.message || 'Application details could not be loaded.') }
  }

  const terminal = ['APPROVED', 'REJECTED'].includes(detail?.status)

  return (
    <div className="applications-workspace">
      <section className="admin-panel applications-inbox">
        <div className="admin-panel__heading"><div><p className="eyebrow">Controlled onboarding</p><h2>Hospital applications</h2></div><button className="text-button" type="button" disabled={loading} onClick={() => perform(() => refreshList(), 'Applications refreshed.')}>Refresh</button></div>
        {loading ? <LoadingSpinner label="Loading applications…" /> : applications.length === 0 ? <p className="admin-empty">No hospital applications have been submitted.</p> : <div className="application-inbox-list">{applications.map((item) => <button className={`application-inbox-item ${selectedId === item.id ? 'is-active' : ''}`} key={item.id} type="button" onClick={() => selectApplication(item.id)}>
          <span className={`application-status-badge application-status-badge--${item.status.toLowerCase()}`}>{STATUSES.find(([value]) => value === item.status)?.[1] || item.status}</span>
          <strong>{item.facility_name}</strong><span>{item.reference}</span><small>{item.county} · {new Date(item.created_at).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' })}</small>
        </button>)}</div>}
      </section>
      {error && <p className="admin-error" role="alert">{error}</p>}{notice && <p className="admin-success" role="status">{notice}</p>}
      {detail && <div className="application-review-detail">
        <section className="admin-panel">
          <div className="admin-panel__heading"><div><p className="eyebrow">{detail.reference}</p><h2>{detail.facility_name}</h2></div><span className={`application-status-badge application-status-badge--${detail.status.toLowerCase()}`}>{STATUSES.find(([value]) => value === detail.status)?.[1] || detail.status}</span></div>
          <div className="application-review-grid">
            <div><h3>Institution</h3><dl><dt>Category / level</dt><dd>{detail.facility_category} {detail.facility_level && `· ${detail.facility_level}`}</dd><dt>Ownership</dt><dd>{detail.ownership.replaceAll('_', ' ')}</dd><dt>Legal entity</dt><dd>{detail.legal_entity_type || 'Not supplied'}</dd><dt>Location</dt><dd>{[detail.address, detail.town, detail.sub_county, detail.county].filter(Boolean).join(', ')}</dd><dt>Landmark</dt><dd>{detail.landmark || 'Not supplied'}</dd><dt>Official contacts</dt><dd>{detail.official_phone} · {detail.official_email}</dd><dt>Newly constructed</dt><dd>{detail.newly_constructed ? 'Yes' : 'No'}</dd></dl></div>
            <div><h3>Authorized applicant</h3><dl><dt>Name and role</dt><dd>{detail.applicant_name}, {detail.applicant_title}</dd><dt>Contacts</dt><dd>{detail.applicant_email} · {detail.applicant_phone}</dd><dt>Director / official administrator</dt><dd>{detail.applicant_is_director ? 'Yes' : 'No'}</dd></dl><h3>Regulatory information</h3><dl><dt>Regulator</dt><dd>{detail.regulator_name}</dd><dt>Registration number</dt><dd>{detail.regulatory_registration_number}</dd><dt>Operating licence</dt><dd>{detail.regulatory_licence_number}, expires {detail.regulatory_licence_expiry}</dd><dt>Verification with regulator</dt><dd>{detail.regulatory_verified ? 'Verified' : 'Not verified'}</dd></dl></div>
          </div>
        </section>

        <section className="admin-panel">
          <div className="admin-panel__heading"><div><p className="eyebrow">Evidence</p><h2>Supporting documents</h2></div><span>{detail.documents.length} files</span></div>
          <div className="application-document-list">{detail.documents.map((document) => <article key={document.id} className="application-document-review">
            <div className="application-document-review__title"><div><strong>{document.label}</strong><small>{document.original_filename} · {(document.size_bytes / 1024 / 1024).toFixed(2)} MB</small></div><span className={`application-status-badge application-status-badge--${document.review_status.toLowerCase()}`}>{document.review_status.replaceAll('_', ' ')}</span></div>
            <div className="application-document-review__actions"><button className="admin-secondary-button" type="button" onClick={() => perform(() => downloadApplicationDocument(document.id, session, document.original_filename), 'Document downloaded.')}>Download securely</button>
              {!terminal && <><input aria-label={`Review comment for ${document.label}`} placeholder="Required if rejecting or requesting replacement" value={documentComments[document.id] ?? document.review_comment} onChange={(event) => setDocumentComments((current) => ({ ...current, [document.id]: event.target.value }))} /><button type="button" onClick={() => perform(async () => { await reviewApplicationDocument(document.id, { review_status: 'VERIFIED', comment: documentComments[document.id] ?? document.review_comment ?? '' }, session) }, 'Document marked verified.')}>Verify</button><button type="button" onClick={() => perform(async () => { await reviewApplicationDocument(document.id, { review_status: 'REJECTED', comment: documentComments[document.id] ?? '' }, session) }, 'Document marked rejected.')}>Reject</button><button type="button" onClick={() => perform(async () => { await reviewApplicationDocument(document.id, { review_status: 'REPLACEMENT_REQUIRED', comment: documentComments[document.id] ?? '' }, session) }, 'Replacement requested.')}>Request replacement</button></>}
            </div>
            {document.review_comment && <p className="application-document-comment">Reviewer note: {document.review_comment}</p>}
          </article>)}</div>
        </section>

        {!terminal && <section className="admin-panel">
          <div className="admin-panel__heading"><div><p className="eyebrow">Regulator confirmation</p><h2>Record official licence verification</h2></div><span className={`system-status system-status--${detail.regulatory_verified ? 'approved' : 'pending'}`}>{detail.regulatory_verified ? 'Verified' : 'Not verified'}</span></div>
          <p className="application-regulatory-note">Verify the institution registration and current operating licence directly with {detail.regulator_name}. This records the regulator's confirmation; MediLocate does not issue or replace a government licence.</p>
          <div className="application-review-grid application-regulatory-form"><label>Verification method<input value={regulator.method} onChange={(event) => setRegulator({ ...regulator, method: event.target.value })} placeholder="Official register, regulator response…" /></label><label>Regulator reference<input value={regulator.reference} onChange={(event) => setRegulator({ ...regulator, reference: event.target.value })} placeholder="Registry ID or correspondence reference" /></label><label className="application-form__wide">Verification notes<textarea rows="3" value={regulator.notes} onChange={(event) => setRegulator({ ...regulator, notes: event.target.value })} /></label></div>
          <div className="system-card-actions"><button className="admin-primary-button" type="button" disabled={working} onClick={() => perform(() => recordRegulatoryCheck(detail.id, { ...regulator, verified: true }, session), 'Regulator verification recorded.')}>Confirm verified</button><button className="admin-secondary-button" type="button" disabled={working} onClick={() => perform(() => recordRegulatoryCheck(detail.id, { verified: false, method: regulator.method, reference: regulator.reference, notes: regulator.notes }, session), 'Regulatory check saved as unverified.')}>Mark unverified</button></div>
        </section>}

        {!terminal && <section className="admin-panel application-decision-panel">
          <h2>Application decision</h2><label>Decision notes or additional information request<textarea rows="3" value={decisionMessage} onChange={(event) => setDecisionMessage(event.target.value)} placeholder="Explain missing information or the decision for the applicant" /></label>
          <div className="system-card-actions">
            <button className="admin-secondary-button" type="button" disabled={working} onClick={() => perform(() => updateApplicationStatus(detail.id, { status: 'UNDER_REVIEW' }, session), 'Application marked under review.')}>Mark under review</button>
            <button className="admin-secondary-button" type="button" disabled={working || !decisionMessage.trim()} onClick={() => perform(() => updateApplicationStatus(detail.id, { status: 'ADDITIONAL_INFORMATION_REQUIRED', message: decisionMessage }, session), 'Additional information requested.')}>Request information</button>
            <button className="system-danger-button" type="button" disabled={working || !decisionMessage.trim()} onClick={() => perform(() => updateApplicationStatus(detail.id, { status: 'REJECTED', message: decisionMessage }, session), 'Application rejected.')}>Reject application</button>
            <button className="admin-primary-button" type="button" disabled={working || !detail.regulatory_verified} onClick={() => perform(() => approveHospitalApplication(detail.id, decisionMessage, session), 'Application approved and hospital listing created.')}>Approve and create hospital listing</button>
          </div>
        </section>}

        {detail.status === 'APPROVED' && <section className="admin-panel"><div className="admin-panel__heading"><div><p className="eyebrow">Account onboarding</p><h2>Hospital administrator</h2></div><span>{detail.hospital_admin_assigned ? 'Account activated' : detail.invitation_sent ? 'Invitation sent' : 'Not invited'}</span></div>
          {detail.hospital_admin_assigned ? <p className="admin-success">An administrator account is assigned to this hospital.</p> : <><p>Invite {detail.applicant_name} at {detail.applicant_email} to activate the hospital administrator account and set a password.</p><button className="admin-primary-button" type="button" disabled={working} onClick={() => perform(() => inviteHospitalAdmin(detail.id, session), 'Administrator invitation sent by email.')}>{detail.invitation_sent ? 'Resend invitation' : 'Send administrator invitation'}</button></>}
        </section>}

        <section className="admin-panel"><div className="admin-panel__heading"><div><p className="eyebrow">Audit history</p><h2>Review activity</h2></div></div>
          {detail.audit_events.length ? <ul className="admin-updates">{detail.audit_events.map((event, index) => <li key={`${event.action}-${event.created_at}-${index}`}><span className="update-dot"/><div><strong>{event.action.replaceAll('_', ' ')}</strong><p>{event.actor}{event.details?.to && ` · ${event.details.from || ''} → ${event.details.to}`}{event.details?.message && ` · ${event.details.message}`}</p></div><time dateTime={event.created_at}>{new Date(event.created_at).toLocaleString()}</time></li>)}</ul> : <p className="admin-empty">No review actions recorded.</p>}
        </section>
      </div>}
    </div>
  )
}

export default HospitalApplicationsPanel
