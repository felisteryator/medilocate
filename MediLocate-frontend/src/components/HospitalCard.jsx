import { Link } from 'react-router-dom'
import { capacityText, isStale, staleText } from '../utils/availability.js'

function PhoneIcon() {
  return (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1.9.4 1.8.7 2.7a2 2 0 0 1-.5 2.1L8 9.8a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.7.7a2 2 0 0 1 1.7 2z" />
    </svg>
  )
}

function HospitalCard({ hospital }) {
  const detailsUrl = `/hospitals/${hospital.id}`

  return (
    <article className="hospital-card">
      <div className="hospital-card__topline">
        <span className="hospital-card__icon" aria-hidden="true">+</span>
        <div className="hospital-card__tags">
          {hospital.distance_km != null && <span className="distance-label">{hospital.distance_km.toFixed(1)} km away</span>}
          {hospital.is_verified && <span className="verified-label">MediLocate verified</span>}
        </div>
      </div>
      <h3><Link to={detailsUrl}>{hospital.name}</Link></h3>
      <p className="hospital-location">{[hospital.city, hospital.region].filter(Boolean).join(', ')}</p>
      {hospital.address && <p className="hospital-address">{hospital.address}</p>}

      {hospital.matches?.length > 0 && <ul className="match-list" aria-label="What you searched for">
        {hospital.matches.map((match) => {
          const available = match.availability === 'AVAILABLE'
          const capacity = capacityText(match)
          return <li key={`${match.capability_type}-${match.requested}-${match.name}`}>
            <span className={`match-dot ${available ? '' : 'match-dot--limited'}`} aria-hidden="true" />
            <span className="match-name">{match.requested}</span>
            <span className={`match-status ${available ? '' : 'match-status--limited'}`}>
              {available ? 'Available' : 'Limited'}
            </span>
            {(capacity || isStale(match.last_updated)) && <span className="match-detail">
              {capacity}
              {isStale(match.last_updated) && <span className="stale-note">{capacity ? ' · ' : ''}{staleText(match.last_updated)}</span>}
            </span>}
          </li>
        })}
      </ul>}

      <div className="hospital-card__bottom">
        {hospital.phone && <a href={`tel:${hospital.phone.replace(/\s/g, '')}`} className="phone-link"><PhoneIcon />{hospital.phone}</a>}
        {hospital.emergency_services && <span className="emergency-label">Emergency care</span>}
      </div>
      <Link className="hospital-card__details" to={detailsUrl}>View hospital details <span aria-hidden="true">→</span></Link>
    </article>
  )
}

export default HospitalCard
