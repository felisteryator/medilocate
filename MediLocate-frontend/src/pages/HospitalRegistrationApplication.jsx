import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { submitHospitalApplication } from '../services/hospitalOnboarding.js'
import { KENYA_COUNTIES as COUNTIES } from '../constants/options.js'

const CATEGORIES = [
  'Dental clinic', 'Dispensary', 'Eye clinic', 'Mobile clinic', 'Basic health centre',
  'Comprehensive health centre', 'Maternity home', 'Nursing home', 'Cottage hospital',
  'Internship training centre', 'Primary care hospital', 'County hospital',
  'County referral hospital', 'Specialized tertiary referral hospital',
  'National referral and teaching hospital', 'Specialized hospital', 'Other',
]

const REGULATORS = [
  'Kenya Medical Practitioners and Dentists Council',
  'Nursing Council of Kenya',
  'Clinical Officers Council',
  'Kenya Medical Laboratory Technicians and Technologists Board',
  'Pharmacy and Poisons Board',
  'Other regulator',
]

const INITIAL = {
  facility_name: '', facility_category: '', facility_level: '', ownership: '', legal_entity_type: '',
  newly_constructed: false, county: '', sub_county: '', town: '', address: '', landmark: '',
  official_phone: '', official_email: '', applicant_name: '', applicant_title: '', applicant_email: '',
  applicant_phone: '', applicant_is_director: false, regulator_name: REGULATORS[0],
  regulator_other: '', facility_category_other: '',
  regulatory_registration_number: '', regulatory_licence_number: '', regulatory_licence_expiry: '',
}

const DOCUMENTS = [
  { type: 'REGISTRATION_CERTIFICATE', label: 'Current health institution registration certificate', required: true },
  { type: 'CURRENT_OPERATING_LICENSE', label: 'Current health institution operating licence', required: true },
  { type: 'LEGAL_ENTITY_PROOF', label: 'Institution legal identity document', required: true },
  { type: 'APPLICANT_ID', label: 'Authorized applicant national ID or passport', required: true },
  { type: 'APPLICANT_AUTHORIZATION', label: 'Evidence that the applicant is authorized to represent the institution', required: true },
  { type: 'SANITATION_REPORT', label: 'County health team sanitation inspection report (where applicable)' },
  { type: 'APPLICANT_PHOTO', label: 'Current passport-size photograph of the applicant' },
  { type: 'DIRECTORS_IDS', label: 'Certified IDs or passports for directors/trustees (where applicable)' },
  { type: 'COMPANY_CR12', label: 'Current CR12 (private companies only)' },
  { type: 'PERSONNEL_QUALIFICATIONS', label: 'Healthcare personnel academic and professional certificates' },
  { type: 'PERSONNEL_REGISTRATION_LICENSES', label: 'Healthcare personnel regulator registration and current practising licences' },
  { type: 'OFFICER_IN_CHARGE_STATUS', label: 'Officer-in-charge professional status evidence' },
  { type: 'PERSONNEL_EMPLOYMENT_EVIDENCE', label: 'Healthcare personnel employment contracts or job offers' },
  { type: 'ENVIRONMENTAL_COMPLIANCE', label: 'NEMA environmental compliance certificate' },
  { type: 'MEDICAL_WASTE_CONTRACT', label: 'Contract with a NEMA-approved medical-waste provider (alternative to certificate)' },
  { type: 'EQUIPMENT_LIST', label: 'List of equipment available at the institution' },
  { type: 'DATA_CONTROLLER_CERTIFICATE', label: 'Data controller certificate, where applicable' },
  { type: 'APPROVED_ARCHITECTURAL_PLAN', label: 'County-approved architectural plan (newly constructed premises only)' },
]

const OWNERSHIP_OPTIONS = [
  ['NATIONAL_GOVERNMENT', 'National government'], ['COUNTY_GOVERNMENT', 'County government'],
  ['PRIVATE', 'Private'], ['FAITH_BASED', 'Faith based'], ['NGO', 'NGO'], ['OTHER', 'Other'],
]
const TODAY = new Date().toISOString().slice(0, 10)

function HospitalRegistrationApplication() {
  const [values, setValues] = useState(INITIAL)
  const [files, setFiles] = useState({})
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState(null)

  const documentChecklist = useMemo(() => DOCUMENTS.map((document) => {
    const isKmpdc = values.regulator_name === REGULATORS[0]
    if (!isKmpdc && !['REGISTRATION_CERTIFICATE', 'CURRENT_OPERATING_LICENSE', 'LEGAL_ENTITY_PROOF', 'APPLICANT_ID', 'APPLICANT_AUTHORIZATION'].includes(document.type)) {
      return { ...document, visible: false }
    }
    if (document.type === 'LEGAL_ENTITY_PROOF') {
      const descriptions = {
        PRIVATE: values.legal_entity_type.toLowerCase().includes('company') ? 'Certificate of incorporation or business registration' : 'Business registration or other legal identity record',
        FAITH_BASED: 'Trustee deed or faith-based organization registration record',
        NGO: 'NGO registration certificate',
        COUNTY_GOVERNMENT: 'Letter or authorization from the County Secretary',
        NATIONAL_GOVERNMENT: 'Government establishment or authorization document',
        OTHER: 'Document establishing the institution’s legal identity',
      }
      return { ...document, label: descriptions[values.ownership] || document.label }
    }
    if (document.type === 'COMPANY_CR12') return { ...document, visible: values.ownership === 'PRIVATE' && values.legal_entity_type.toLowerCase().includes('company') }
    if (document.type === 'DIRECTORS_IDS') return { ...document, visible: ['PRIVATE', 'FAITH_BASED', 'NGO'].includes(values.ownership) }
    if (document.type === 'APPROVED_ARCHITECTURAL_PLAN') return { ...document, visible: values.newly_constructed }
    return document
  }), [values.ownership, values.legal_entity_type, values.newly_constructed, values.regulator_name])

  function update(event) {
    const { name, value, type, checked } = event.target
    setValues((current) => ({ ...current, [name]: type === 'checkbox' ? checked : value }))
  }

  function addFiles(type, selected) {
    setFiles((current) => ({ ...current, [type]: [...(current[type] || []), ...Array.from(selected)] }))
  }

  function removeFile(type, index) {
    setFiles((current) => ({ ...current, [type]: current[type].filter((_, itemIndex) => itemIndex !== index) }))
  }

  async function submit(event) {
    event.preventDefault()
    setError('')
    const required = documentChecklist.filter((document) => document.required).map((document) => document.type)
    const missing = required.filter((type) => !files[type]?.length)
    if (missing.length) {
      setError('Upload each required document before submitting. Each is reviewed separately.')
      return
    }
    const uploads = documentChecklist.flatMap((document) => (files[document.type] || []).map((file) => ({
      documentType: document.type,
      label: document.label,
      file,
    })))
    if (!uploads.length || uploads.length > 30) {
      setError('Attach between 1 and 30 individual documents.')
      return
    }
    setLoading(true)
    try {
      const { regulator_other: _regulatorOther, facility_category_other: _categoryOther, ...submittedValues } = values
      const applicationValues = {
        ...submittedValues,
        facility_category: values.facility_category === 'Other' ? `Other - ${values.facility_category_other}` : values.facility_category,
        regulator_name: values.regulator_name === 'Other regulator' ? values.regulator_other : values.regulator_name,
      }
      setResult(await submitHospitalApplication(applicationValues, uploads))
      window.scrollTo({ top: 0, behavior: 'smooth' })
    } catch (submissionError) {
      setError(submissionError.message || 'The application could not be submitted.')
    } finally {
      setLoading(false)
    }
  }

  if (result) return (
    <section className="account-page">
      <div className="account-card account-card--wide application-confirmation" role="status">
        <p className="eyebrow">Application received</p><h1>Thank you for applying</h1>
        <p>{result.detail}</p>
        <dl><dt>Reference number</dt><dd>{result.reference}</dd><dt>Initial status</dt><dd>{result.status}</dd><dt>One-time access code</dt><dd className="application-access-code">{result.access_code}</dd></dl>
        <p>Keep the access code private. We also sent it to the applicant email address.</p>
        <Link className="account-button-link" to={`/application-status?reference=${encodeURIComponent(result.reference)}`}>Track this application</Link>
      </div>
    </section>
  )

  return (
    <section className="account-page application-page">
      <div className="account-card account-card--wide">
        <Link className="back-link" to="/partner-with-medilocate">← Back to hospital partnerships</Link>
        <p className="eyebrow">Hospital partnership application</p><h1>Request hospital registration</h1>
        <p className="account-intro">Complete the institutional details and provide current regulatory registration and operating licence information. Submission does not create a hospital listing or administrator account and does not guarantee MediLocate approval.</p>
        <form className="application-form" onSubmit={submit}>
          <fieldset><legend>Institution details</legend>
            <label className="application-form__wide">Official hospital or institution name<input required maxLength="200" name="facility_name" value={values.facility_name} onChange={update} /></label>
            <label>Institution category<select required name="facility_category" value={values.facility_category} onChange={update}><option value="">Select category</option>{CATEGORIES.map((item) => <option key={item}>{item}</option>)}</select></label>
            {values.facility_category === 'Other' && <label>Specify institution category<input required name="facility_category_other" value={values.facility_category_other || ''} onChange={update} /></label>}
            <label>Facility level<select name="facility_level" value={values.facility_level} onChange={update}><option value="">Select if applicable</option>{['Level 2', 'Level 3', 'Level 4', 'Level 5', 'Level 6'].map((item) => <option key={item}>{item}</option>)}</select></label>
            <label>Ownership type<select required name="ownership" value={values.ownership} onChange={update}><option value="">Select ownership</option>{OWNERSHIP_OPTIONS.map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></label>
            <label>Legal entity type<input name="legal_entity_type" value={values.legal_entity_type} onChange={update} placeholder="Company, trust, county facility…" /></label>
            <label className="application-checkbox"><input type="checkbox" name="newly_constructed" checked={values.newly_constructed} onChange={update} /> Newly constructed premises</label>
          </fieldset>
          <fieldset><legend>Physical location</legend>
            <label>County<select required name="county" value={values.county} onChange={update}><option value="">Select county</option>{COUNTIES.map((county) => <option key={county}>{county}</option>)}</select></label>
            <label>Sub-county<input required name="sub_county" value={values.sub_county} onChange={update} /></label>
            <label>Town or market<input name="town" value={values.town} onChange={update} /></label>
            <label>Physical address<input required name="address" maxLength="255" value={values.address} onChange={update} /></label>
            <label className="application-form__wide">Prominent landmark<input name="landmark" value={values.landmark} onChange={update} /></label>
          </fieldset>
          <fieldset><legend>Official institution contact</legend>
            <label>Official telephone<input required type="tel" name="official_phone" value={values.official_phone} onChange={update} /></label>
            <label>Official email<input required type="email" name="official_email" value={values.official_email} onChange={update} /></label>
          </fieldset>
          <fieldset><legend>Authorized applicant</legend>
            <label>Full name<input required name="applicant_name" value={values.applicant_name} onChange={update} /></label>
            <label>Official title or role<input required name="applicant_title" value={values.applicant_title} onChange={update} /></label>
            <label>Applicant email<input required type="email" name="applicant_email" value={values.applicant_email} onChange={update} /></label>
            <label>Applicant telephone<input required type="tel" name="applicant_phone" value={values.applicant_phone} onChange={update} /></label>
            <label className="application-checkbox application-form__wide"><input type="checkbox" name="applicant_is_director" checked={values.applicant_is_director} onChange={update} /> I am a director or official administrator of this institution</label>
          </fieldset>
          <fieldset><legend>Official registration and licence</legend>
            <label>Relevant regulator<select required name="regulator_name" value={values.regulator_name} onChange={update}>{REGULATORS.map((regulator) => <option key={regulator}>{regulator}</option>)}</select></label>
            {values.regulator_name === 'Other regulator' && <label>Regulator name<input required maxLength="160" name="regulator_other" value={values.regulator_other} onChange={update} placeholder="Enter regulator's official name" /></label>}
            <label>Regulatory registration number<input required name="regulatory_registration_number" value={values.regulatory_registration_number} onChange={update} /></label>
            <label>Current operating licence number<input required name="regulatory_licence_number" value={values.regulatory_licence_number} onChange={update} /></label>
            <label>Licence expiry date<input required type="date" min={TODAY} name="regulatory_licence_expiry" value={values.regulatory_licence_expiry} onChange={update} /></label>
            <p className="application-form__wide application-note">MediLocate approval is separate from government registration and licensing. A system administrator must verify these details with the relevant regulator before approval.</p>
          </fieldset>
          <fieldset className="application-documents"><legend>Supporting documents</legend>
            <p className="application-form__wide application-note">Upload PDF, PNG, or JPEG files up to 10 MB each. Required items support identity, current licensing, and applicant authority. {values.regulator_name === REGULATORS[0] ? 'The additional checklist references KMPDC Form XIII and changes with ownership and premises; only include items relevant to your institution.' : 'The additional checklist is tailored to your selected regulator; include other relevant evidence if available.'} Reviewers may request further information.</p>
            {documentChecklist.filter((item) => item.visible !== false).map((item) => (
              <div className="application-document-upload" key={item.type}>
                <label>{item.label}{item.required && <strong>Required</strong>}<input type="file" accept=".pdf,.png,.jpg,.jpeg,application/pdf,image/png,image/jpeg" multiple onChange={(event) => { addFiles(item.type, event.target.files); event.target.value = '' }} /></label>
                {(files[item.type] || []).length > 0 && <ul>{files[item.type].map((file, index) => <li key={`${file.name}-${index}`}>{file.name}<button type="button" onClick={() => removeFile(item.type, index)} aria-label={`Remove ${file.name}`}>Remove</button></li>)}</ul>}
              </div>
            ))}
          </fieldset>
          <label className="application-consent application-form__wide"><input required type="checkbox" /> I confirm that the information is accurate and that I am authorized to submit these documents on behalf of the institution.</label>
          {error && <p className="account-error application-form__wide" role="alert">{error}</p>}
          <button className="application-form__wide" type="submit" disabled={loading}>{loading ? 'Submitting application…' : 'Submit application'}</button>
        </form>
      </div>
    </section>
  )
}

export default HospitalRegistrationApplication
