import { Link } from 'react-router-dom'

function HospitalPartnership() {
  return (
    <div className="partnership-page">
      <section className="partnership-hero">
        <Link className="back-link" to="/">← Back to MediLocate</Link>
        <p className="eyebrow">For healthcare institutions</p>
        <h1>Partner with MediLocate</h1>
        <p>Help patients and caregivers find your hospital and understand the care, facilities, and equipment you provide.</p>
        <Link className="account-button-link" to="/hospital-registration">Request hospital registration <span aria-hidden="true">→</span></Link>
      </section>
      <section className="partnership-content">
        <div>
          <p className="eyebrow">A clear, verified listing</p>
          <h2>What partnership provides</h2>
          <p>MediLocate gives people one place to discover hospitals, contact them, and review the availability information each hospital shares.</p>
          <p>Hospital registration is reviewed by MediLocate. Applications must include supporting institutional documents and current regulatory registration and licence information.</p>
        </div>
        <div className="partnership-steps">
          <article><span>01</span><h3>Submit an application</h3><p>Provide the institution and authorized applicant details, then upload each relevant document separately.</p></article>
          <article><span>02</span><h3>Verification and review</h3><p>MediLocate reviews the application and checks the institution's regulatory details with the appropriate regulator. We may request more information.</p></article>
          <article><span>03</span><h3>Decision and account invitation</h3><p>If approved, a system administrator creates the MediLocate hospital listing and invites the authorized representative to activate an administrator account.</p></article>
        </div>
      </section>
      <section className="partnership-notice">
        <h2>Approval is not a government licence</h2>
        <p>MediLocate approval is only approval to appear on this platform. It does not register or license a health institution, and submitting an application does not guarantee approval. Applicants remain responsible for meeting requirements from the regulator that applies to their institution.</p>
        <p>For institutions applying under the Kenya Medical Practitioners and Dentists Council (KMPDC), the application checklist is informed by its published <a href="https://kmpdc.go.ke/resources/forms/2024/KMPDC_Application_for_Registration_of_a_New_Health_Institution_FORM_XIII.pdf" target="_blank" rel="noreferrer">Form XIII</a>. Requirements can vary by institution type, ownership, and circumstances; the system administrator will confirm which documents apply.</p>
      </section>
      <section className="partnership-cta"><div><h2>Ready to apply?</h2><p>Prepare the institution's current registration and operating licence, proof of legal identity, and authorization for the applicant.</p></div><Link className="account-button-link" to="/hospital-registration">Request Hospital Registration</Link></section>
    </div>
  )
}

export default HospitalPartnership
