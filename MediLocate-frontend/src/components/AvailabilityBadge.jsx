const labels = {
  AVAILABLE: 'Available',
  LIMITED: 'Limited',
  MAINTENANCE: 'Under maintenance',
  UNAVAILABLE: 'Unavailable',
  UNKNOWN: 'Not reported',
}

const styles = {
  AVAILABLE: 'available',
  LIMITED: 'limited',
  MAINTENANCE: 'maintenance',
  UNAVAILABLE: 'unavailable',
}

function AvailabilityBadge({ status }) {
  return <span className={`availability-badge availability-badge--${styles[status] || 'unknown'}`}>{labels[status] || 'Not reported'}</span>
}

export default AvailabilityBadge
