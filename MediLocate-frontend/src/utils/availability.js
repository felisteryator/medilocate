// Shared wording for availability, so every page describes it the same way.

// Information older than this is flagged, so nobody travels on an old report.
export const STALE_AFTER_DAYS = 3

const DAY_MS = 24 * 60 * 60 * 1000

export function daysSince(value, now = Date.now()) {
  if (!value) return null
  return Math.floor((now - new Date(value).getTime()) / DAY_MS)
}

export function isStale(value) {
  const days = daysSince(value)
  return days != null && days >= STALE_AFTER_DAYS
}

export function staleText(value) {
  const days = daysSince(value)
  return `Not updated in ${days} ${days === 1 ? 'day' : 'days'}`
}

export function formatDate(value) {
  return new Date(value).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' })
}

// "3 of 5 free · 1 under maintenance" for equipment, "2 of 10 beds free" for facilities.
export function capacityText(item) {
  if (item.total_beds != null && item.available_beds != null) {
    return `${item.available_beds} of ${item.total_beds} ${item.total_beds === 1 ? 'bed' : 'beds'} free`
  }
  if (item.total_quantity != null && item.available_quantity != null) {
    const parts = [`${item.available_quantity} of ${item.total_quantity} free`]
    if (item.maintenance_quantity > 0) parts.push(`${item.maintenance_quantity} under maintenance`)
    return parts.join(' · ')
  }
  return ''
}
