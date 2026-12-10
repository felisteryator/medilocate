import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../context/AuthContext.js'
import AvailabilityBadge from '../components/AvailabilityBadge.jsx'
import LoadingSpinner from '../components/LoadingSpinner.jsx'
import Modal from '../components/Modal.jsx'
import { KENYA_COUNTIES, RESOURCE_OPTIONS } from '../constants/options.js'
import { capacityText, formatDate, isStale, staleText } from '../utils/availability.js'
import {
  createCapability,
  deleteCapability,
  getHospitalResources,
  getMyHospital,
  updateCapability,
  updateHospitalProfile,
} from '../services/hospitalAdmin.js'

const SECTIONS = [
  { id: 'overview', label: 'Overview' },
  { id: 'hospital', label: 'Hospital profile' },
  { id: 'facilities', label: 'Facilities' },
  { id: 'equipment', label: 'Equipment' },
  { id: 'services', label: 'Medical services' },
]
const AVAILABILITY = [
  ['AVAILABLE', 'Available'],
  ['LIMITED', 'Limited'],
  ['MAINTENANCE', 'Under maintenance'],
  ['UNAVAILABLE', 'Unavailable'],
  ['UNKNOWN', 'Not reported'],
]
const EMPTY_PROFILE = { name: '', description: '', phone: '', email: '', address: '', city: '', region: '', emergency_services: false, latitude: '', longitude: '' }
const EMPTY_CAPABILITY = { name: '', description: '', availability: 'UNKNOWN', total_quantity: 0, available_quantity: 0, maintenance_quantity: 0, total_beds: '', available_beds: '' }
const STATUS_LABELS = Object.fromEntries(AVAILABILITY)
const OTHER_NAME = '__other__'
const COUNTY_VALUES = KENYA_COUNTIES.map((county) => `${county} County`)

function profileValues(hospital) {
  if (!hospital) return EMPTY_PROFILE
  return Object.fromEntries(Object.keys(EMPTY_PROFILE).map((field) => [field, hospital[field] ?? EMPTY_PROFILE[field]]))
}

// Roughly Kenya's borders, to catch swapped or mistyped coordinates.
function outsideKenya(latitude, longitude) {
  return latitude < -5 || latitude > 5.5 || longitude < 33.5 || longitude > 42.5
}

function coordinate(value) {
  return value === '' || value == null ? null : Number(Number(value).toFixed(6))
}

function HospitalProfileForm({ hospital, session, updateSession, onSaved }) {
  const [values, setValues] = useState(() => profileValues(hospital))
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [locating, setLocating] = useState('')
  const hasLocation = values.latitude !== '' && values.longitude !== ''
  const latitude = Number(values.latitude)
  const longitude = Number(values.longitude)

  function useCurrentLocation() {
    if (!navigator.geolocation) {
      setLocating('This browser cannot share its location. Enter the coordinates instead.')
      return
    }
    setLocating('Finding your location…')
    navigator.geolocation.getCurrentPosition(
      (position) => {
        setValues((current) => ({ ...current, latitude: position.coords.latitude.toFixed(6), longitude: position.coords.longitude.toFixed(6) }))
        setLocating(`Location found (accurate to about ${Math.round(position.coords.accuracy)} m). Check it on the map, then save.`)
      },
      () => setLocating('Your location was not shared. Enter the coordinates instead.'),
      { enableHighAccuracy: true, timeout: 15000 },
    )
  }

  function updateField(event) {
    const { name, value, checked, type } = event.target
    setValues((current) => ({ ...current, [name]: type === 'checkbox' ? checked : value }))
  }

  async function submit(event) {
    event.preventDefault()
    setSaving(true)
    setError('')
    setNotice('')
    try {
      const saved = await updateHospitalProfile({ ...values, latitude: coordinate(values.latitude), longitude: coordinate(values.longitude) }, session, updateSession)
      onSaved(saved)
      setNotice('Hospital profile saved.')
    } catch (saveError) {
      setError(saveError.message || 'The hospital profile could not be saved.')
    } finally {
      setSaving(false)
    }
  }

  return (
    <section className="admin-panel">
      <div className="admin-panel__heading"><div><p className="eyebrow">Hospital information</p><h2>Manage hospital profile</h2></div>
        {hospital && <span className={`verification-label ${hospital.is_verified ? 'is-approved' : ''}`}>{hospital.is_verified ? 'MediLocate approved' : 'MediLocate review pending'}</span>}
      </div>
      {error && <p className="admin-error" role="alert">{error}</p>}
      {notice && <p className="admin-success" role="status">{notice}</p>}
      <form className="admin-form" onSubmit={submit}>
        <label className="admin-form__wide">Hospital name<input required maxLength={200} name="name" value={values.name} onChange={updateField} /></label>
        <label>Phone<input required maxLength={30} name="phone" type="tel" value={values.phone} onChange={updateField} /></label>
        <label>Email<input maxLength={254} name="email" type="email" value={values.email} onChange={updateField} /></label>
        <label className="admin-form__wide">Address<input required maxLength={255} name="address" value={values.address} onChange={updateField} /></label>
        <label>Town or city<input required maxLength={100} name="city" value={values.city} onChange={updateField} /></label>
        <label>County<select required name="region" value={values.region} onChange={updateField}>
          <option value="">Select county</option>
          {values.region && !COUNTY_VALUES.includes(values.region) && <option value={values.region}>{values.region}</option>}
          {COUNTY_VALUES.map((county) => <option key={county} value={county}>{county}</option>)}
        </select></label>
        <label className="admin-form__wide">Description<textarea rows={4} name="description" value={values.description} onChange={updateField} /></label>
        <label className="admin-checkbox admin-form__wide"><input type="checkbox" name="emergency_services" checked={values.emergency_services} onChange={updateField} /> Emergency services are provided</label>
        <fieldset className="admin-form__wide location-fieldset">
          <legend>Map location</legend>
          <p className="location-help">Patients who share their location see the nearest hospitals first. Without a map location, your hospital is listed after the ones with one.</p>
          <div className="location-fields">
            <label>Latitude<input name="latitude" type="number" step="0.000001" min="-90" max="90" placeholder="-1.292100" value={values.latitude} onChange={updateField} required={values.longitude !== ''} /></label>
            <label>Longitude<input name="longitude" type="number" step="0.000001" min="-180" max="180" placeholder="36.821900" value={values.longitude} onChange={updateField} required={values.latitude !== ''} /></label>
          </div>
          <div className="location-actions">
            <button className="admin-secondary-button" type="button" onClick={useCurrentLocation}>Use my current location</button>
            {hasLocation && <a href={`https://www.openstreetmap.org/?mlat=${latitude}&mlon=${longitude}#map=17/${latitude}/${longitude}`} target="_blank" rel="noreferrer">Check on the map</a>}
            {hasLocation && <button className="text-button" type="button" onClick={() => setValues((current) => ({ ...current, latitude: '', longitude: '' }))}>Remove location</button>}
          </div>
          {locating && <p className="location-status" role="status">{locating}</p>}
          {!hasLocation && <p className="location-warning">No map location yet. Use your current location while at the hospital, or copy the coordinates from Google Maps (right-click the hospital and click the numbers).</p>}
          {hasLocation && outsideKenya(latitude, longitude) && <p className="location-warning">These coordinates are outside Kenya. Check that latitude and longitude are not swapped.</p>}
        </fieldset>
        <div className="admin-form__wide"><button className="admin-primary-button" type="submit" disabled={saving}>{saving ? 'Saving…' : 'Save hospital profile'}</button></div>
      </form>
    </section>
  )
}

function ResourceManager({ type, hospitalId, items, session, updateSession, onChanged }) {
  const [editing, setEditing] = useState(null)
  const [showForm, setShowForm] = useState(false)
  const [values, setValues] = useState(EMPTY_CAPABILITY)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [pendingDelete, setPendingDelete] = useState(null)
  const [customName, setCustomName] = useState(false)
  const nameOptions = RESOURCE_OPTIONS[type]
  const equipment = type === 'equipment'
  const facility = type === 'facilities'
  const titles = { facilities: ['Facilities', 'facility'], equipment: ['Medical equipment', 'equipment item'], services: ['Medical services', 'service'] }
  const [title, singular] = titles[type]

  function beginCreate() {
    setEditing(null)
    setValues(EMPTY_CAPABILITY)
    setCustomName(false)
    setError('')
    setShowForm(true)
  }

  function chooseName(event) {
    const choice = event.target.value
    setCustomName(choice === OTHER_NAME)
    setValues((current) => ({ ...current, name: choice === OTHER_NAME ? '' : choice }))
  }

  function beginEdit(item) {
    setEditing(item)
    setValues({
      name: item.name,
      description: item.description || '',
      availability: item.availability || 'UNKNOWN',
      total_quantity: item.total_quantity ?? 0,
      available_quantity: item.available_quantity ?? 0,
      maintenance_quantity: item.maintenance_quantity ?? 0,
      total_beds: item.total_beds ?? '',
      available_beds: item.available_beds ?? '',
    })
    setCustomName(!nameOptions.includes(item.name))
    setError('')
    setShowForm(true)
  }

  async function submit(event) {
    event.preventDefault()
    setSaving(true)
    setError('')
    const payload = {
      name: values.name.trim(),
      description: values.description.trim(),
      availability: values.availability,
      ...(equipment ? { total_quantity: Number(values.total_quantity), available_quantity: Number(values.available_quantity), maintenance_quantity: Number(values.maintenance_quantity) } : {}),
      // Beds are optional: leave both empty for facilities without beds, like a laboratory.
      ...(facility ? { total_beds: values.total_beds === '' ? null : Number(values.total_beds), available_beds: values.available_beds === '' ? null : Number(values.available_beds) } : {}),
    }
    try {
      if (editing) await updateCapability(hospitalId, type, editing.id, payload, session, updateSession)
      else await createCapability(hospitalId, type, payload, session, updateSession)
      setShowForm(false)
      setEditing(null)
      await onChanged()
    } catch (saveError) {
      setError(saveError.message || `The ${singular} could not be saved.`)
    } finally {
      setSaving(false)
    }
  }

  async function remove(itemId) {
    try {
      await deleteCapability(hospitalId, type, itemId, session, updateSession)
      setPendingDelete(null)
      await onChanged()
    } catch (deleteError) {
      setError(deleteError.message || `The ${singular} could not be deleted.`)
    }
  }

  return (
    <section className="admin-panel">
      <div className="admin-panel__heading"><div><p className="eyebrow">Availability management</p><h2>{title}</h2></div><button className="admin-primary-button" type="button" onClick={beginCreate}>Add {singular}</button></div>
      {error && !showForm && <p className="admin-error" role="alert">{error}</p>}
      {items.length === 0 ? <p className="admin-empty">No {title.toLowerCase()} added yet.</p> : (
        <div className="admin-resource-list">
          {items.map((item) => (
            <article className="admin-resource-row" key={item.id}>
              <div className="admin-resource-row__copy"><h3>{item.name}</h3>{item.description && <p>{item.description}</p>}
                {capacityText(item) && <small>{capacityText(item)}</small>}
                {item.last_updated && <time dateTime={item.last_updated}>Updated {formatDate(item.last_updated)}</time>}
                {isStale(item.last_updated) && <small className="stale-note">{staleText(item.last_updated)}. Please confirm it is still correct.</small>}
              </div>
              <div className="admin-resource-row__actions"><AvailabilityBadge status={item.availability} />
                <button type="button" onClick={() => beginEdit(item)}>Edit</button><button className="delete-button" type="button" onClick={() => { setError(''); setPendingDelete(item) }}>Delete</button>
              </div>
            </article>
          ))}
        </div>
      )}
      {showForm && <form className="admin-form resource-editor" onSubmit={submit}>
        <h3 className="admin-form__wide">{editing ? `Edit ${singular}` : `Add ${singular}`}</h3>
        <label>Name<select autoFocus required value={customName ? OTHER_NAME : values.name} onChange={chooseName}>
          <option value="">Select {singular}</option>
          {nameOptions.map((option) => <option key={option} value={option}>{option}</option>)}
          <option value={OTHER_NAME}>Other (not in this list)</option>
        </select><small>Choosing from the list makes sure patients find it in search.</small></label>
        {customName && <label>Other {singular} name<input required maxLength={200} value={values.name} onChange={(event) => setValues({ ...values, name: event.target.value })} /></label>}
        <label>Availability<select value={values.availability} onChange={(event) => setValues({ ...values, availability: event.target.value })}>{AVAILABILITY.map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></label>
        {equipment && <>
          <label>Total owned<input required min="0" type="number" value={values.total_quantity} onChange={(event) => setValues({ ...values, total_quantity: event.target.value })} /></label>
          <label>Free right now<input required min="0" max={values.total_quantity} type="number" value={values.available_quantity} onChange={(event) => setValues({ ...values, available_quantity: event.target.value })} /></label>
          <label>Under maintenance<input required min="0" max={values.total_quantity} type="number" value={values.maintenance_quantity} onChange={(event) => setValues({ ...values, maintenance_quantity: event.target.value })} /><small>Units being repaired or serviced. Units in use count as neither free nor under maintenance.</small></label>
        </>}
        {facility && <>
          <label>Total beds<input min="0" type="number" value={values.total_beds} onChange={(event) => setValues({ ...values, total_beds: event.target.value })} /><small>Leave empty if this facility has no beds.</small></label>
          <label>Free beds right now<input min="0" max={values.total_beds || undefined} type="number" required={values.total_beds !== ''} value={values.available_beds} onChange={(event) => setValues({ ...values, available_beds: event.target.value })} /></label>
        </>}
        <label className="admin-form__wide">Description<textarea rows={3} value={values.description} onChange={(event) => setValues({ ...values, description: event.target.value })} /></label>
        {error && <p className="admin-error admin-form__wide" role="alert">{error}</p>}
        <div className="admin-form__wide admin-form__actions"><button className="admin-primary-button" type="submit" disabled={saving}>{saving ? 'Saving…' : 'Save'}</button><button className="admin-secondary-button" type="button" onClick={() => { setShowForm(false); setError('') }}>Cancel</button></div>
      </form>}
      <Modal open={Boolean(pendingDelete)} title={`Delete ${singular}?`} onClose={() => setPendingDelete(null)} actions={<><button className="admin-secondary-button" type="button" onClick={() => setPendingDelete(null)}>Cancel</button><button className="system-danger-button" type="button" onClick={() => remove(pendingDelete.id)}>Delete</button></>}>
        <p>Delete “{pendingDelete?.name}”? This action cannot be undone.</p>
        {error && <p className="admin-error" role="alert">{error}</p>}
      </Modal>
    </section>
  )
}

function HospitalAdminDashboard() {
  const { session, updateSession } = useAuth()
  const [activeSection, setActiveSection] = useState('overview')
  const [hospital, setHospital] = useState(null)
  const [resources, setResources] = useState({ facilities: [], equipment: [], services: [], updates: [] })
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [reloadKey, setReloadKey] = useState(0)

  const refreshResources = useCallback(async (hospitalId = hospital?.id) => {
    if (!hospitalId) return
    const data = await getHospitalResources(hospitalId, session, updateSession)
    setResources(data)
  }, [hospital?.id, session, updateSession])

  useEffect(() => {
    let active = true
    async function load() {
      setLoading(true)
      setError('')
      try {
        const profile = await getMyHospital(session, updateSession)
        if (!active) return
        setHospital(profile)
        if (profile) {
          const data = await getHospitalResources(profile.id, session, updateSession)
          if (active) setResources(data)
        } else {
          setResources({ facilities: [], equipment: [], services: [], updates: [] })
        }
      } catch (loadError) {
        if (active) setError(loadError.message || 'The dashboard could not be loaded.')
      } finally {
        if (active) setLoading(false)
      }
    }
    load()
    return () => { active = false }
  }, [session, updateSession, reloadKey])

  const availableEquipment = resources.equipment.reduce((total, item) => total + Number(item.available_quantity || 0), 0)
  const recentUpdates = resources.updates.slice(0, 5)
  const title = SECTIONS.find((section) => section.id === activeSection)?.label || 'Overview'

  return (
    <div className="admin-dashboard">
      <aside className="admin-sidebar">
        <p className="admin-sidebar__label">Hospital administration</p>
        <nav aria-label="Hospital dashboard sections">
          {SECTIONS.map((section) => <button className={activeSection === section.id ? 'is-active' : ''} key={section.id} type="button" onClick={() => setActiveSection(section.id)}>{section.label}</button>)}
        </nav>
        <Link to="/">← Public hospital search</Link>
      </aside>
      <div className="admin-main">
        <div className="admin-page-heading"><div><p className="eyebrow">Administrator dashboard</p><h1>{title}</h1><p>{hospital?.name || `Welcome, ${session.user.first_name || session.username}`}</p></div><span className="admin-role-pill">Hospital administrator</span></div>
        {loading && <div className="status-panel"><LoadingSpinner label="Loading your hospital dashboard…" /></div>}
        {!loading && error && <div className="status-panel status-panel--error" role="alert"><p>{error}</p><button className="text-button" type="button" onClick={() => setReloadKey((key) => key + 1)}>Try again</button></div>}
        {!loading && !error && !hospital && <div className="admin-onboarding"><div><p className="eyebrow">Hospital access</p><h2>No hospital is assigned to this account</h2><p>Hospital administrator access is issued by a system administrator after a hospital application is approved. Contact MediLocate support to resolve this assignment.</p><Link className="contact-button" to="/contact">Contact MediLocate</Link></div></div>}
        {!loading && !error && hospital && activeSection === 'overview' && (
          <>
            {!hospital.is_verified && <div className="admin-notice"><strong>MediLocate review pending</strong><span>Your hospital profile is not shown in public search until a system administrator approves its MediLocate application.</span></div>}
            <div className="admin-stat-grid">
              <article><span>Facilities</span><strong>{resources.facilities.length}</strong><small>listed at your hospital</small></article>
              <article><span>Equipment types</span><strong>{resources.equipment.length}</strong><small>{availableEquipment} currently available units</small></article>
              <article><span>Medical services</span><strong>{resources.services.length}</strong><small>listed at your hospital</small></article>
              <article><span>MediLocate review</span><strong className="admin-stat-grid__status">{hospital.is_verified ? 'Approved' : 'Pending'}</strong><small>{hospital.is_active ? 'Hospital profile active' : 'Hospital profile inactive'}</small></article>
            </div>
            <section className="admin-panel admin-overview-panel"><div className="admin-panel__heading"><div><p className="eyebrow">Recent changes</p><h2>Availability updates</h2></div><button className="text-button" type="button" onClick={() => setActiveSection('equipment')}>Manage resources</button></div>
              {recentUpdates.length ? <ul className="admin-updates">{recentUpdates.map((update) => <li key={update.id}><span className="update-dot" /><div><strong>{update.capability_name}</strong><p>{update.capability_type.toLowerCase()} marked {STATUS_LABELS[update.availability] || 'Not reported'}</p></div><time dateTime={update.changed_at}>{new Date(update.changed_at).toLocaleString()}</time></li>)}</ul> : <p className="admin-empty">No availability changes have been recorded yet.</p>}
            </section>
          </>
        )}
        {!loading && !error && hospital && activeSection === 'hospital' && <HospitalProfileForm hospital={hospital} session={session} updateSession={updateSession} onSaved={setHospital} />}
        {!loading && !error && hospital && ['facilities', 'equipment', 'services'].includes(activeSection) && <ResourceManager type={activeSection} hospitalId={hospital.id} items={resources[activeSection]} session={session} updateSession={updateSession} onChanged={refreshResources} />}
      </div>
    </div>
  )
}

export default HospitalAdminDashboard
