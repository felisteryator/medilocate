import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { getHospitalDetails } from '../services/hospitalService.js'
import { retryWhileWaking } from '../services/api.js'
import AvailabilityBadge from '../components/AvailabilityBadge.jsx'
import LoadingSpinner from '../components/LoadingSpinner.jsx'
import { capacityText, formatDate, isStale, staleText } from '../utils/availability.js'

function ResourceSection({ title, items, type }) {
  return (
    <section className="resource-section" aria-labelledby={`resource-${type}`}>
      <div className="resource-heading"><h2 id={`resource-${type}`}>{title}</h2><span>{items.length}</span></div>
      {items.length === 0 ? <p className="resource-empty">No {title.toLowerCase()} have been added yet.</p> : (
        <ul className="resource-list">
          {items.map((item) => (
            <li className="resource-item" key={item.id}>
              <div className="resource-item__copy"><h3>{item.name}</h3>{item.description && <p>{item.description}</p>}
                {capacityText(item) && <span className="quantity-label">{capacityText(item)}</span>}
              </div>
              <div className="resource-item__status"><AvailabilityBadge status={item.availability} />
                {item.last_updated && <time dateTime={item.last_updated}>Updated {formatDate(item.last_updated)}</time>}
                {isStale(item.last_updated) && <span className="stale-note">{staleText(item.last_updated)}</span>}
              </div>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}

function HospitalDetails() {
  const { id } = useParams()
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [reloadKey, setReloadKey] = useState(0)

  useEffect(() => {
    const controller = new AbortController()
    async function loadDetails() {
      setLoading(true)
      setError('')
      try {
        setData(await retryWhileWaking(() => getHospitalDetails(id, { signal: controller.signal })))
      } catch (loadError) {
        if (loadError.name !== 'AbortError') setError(loadError.message || 'Hospital details could not be loaded.')
      } finally {
        if (!controller.signal.aborted) setLoading(false)
      }
    }
    loadDetails()
    return () => controller.abort()
  }, [id, reloadKey])

  if (loading) return <section className="hospital-detail-status status-panel"><LoadingSpinner label="Loading hospital details…" /></section>
  if (error) return (
    <section className="hospital-detail-status status-panel status-panel--error" role="alert">
      <p>{error}</p><button className="text-button" type="button" onClick={() => setReloadKey((value) => value + 1)}>Try again</button>
      <Link className="text-button" to="/">Back to hospital search</Link>
    </section>
  )

  const { hospital, facilities, equipment, services } = data
  return (
    <div className="hospital-detail-page">
      <Link className="back-link" to="/">← Back to hospitals</Link>
      <section className="hospital-profile">
        <div className="hospital-profile__icon" aria-hidden="true">+</div>
        <div className="hospital-profile__main">
          <div className="profile-tags">{hospital.is_verified && <span className="verified-label">MediLocate verified</span>}{hospital.emergency_services && <span className="emergency-label">Emergency care</span>}</div>
          <h1>{hospital.name}</h1>
          <p className="hospital-profile__location">{[hospital.address, hospital.city, hospital.region].filter(Boolean).join(', ')}</p>
          {hospital.description && <p className="hospital-profile__description">{hospital.description}</p>}
          <div className="hospital-contact-actions">
            {hospital.phone && <a className="contact-button contact-button--primary" href={`tel:${hospital.phone}`}>Call hospital <span aria-hidden="true">↗</span></a>}
            {hospital.email && <a className="contact-button" href={`mailto:${hospital.email}`}>Email hospital</a>}
          </div>
        </div>
      </section>
      <div className="hospital-resources">
        <ResourceSection title="Facilities" items={facilities} type="facilities" />
        <ResourceSection title="Medical equipment" items={equipment} type="equipment" />
        <ResourceSection title="Medical services" items={services} type="services" />
      </div>
      <p className="availability-note">Availability information can change. Please call the hospital to confirm before traveling.</p>
    </div>
  )
}

export default HospitalDetails
