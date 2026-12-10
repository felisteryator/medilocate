import { adminRequest } from './hospitalAdmin.js'

function asList(data, label) {
  const values = Array.isArray(data) ? data : data.results
  if (!Array.isArray(values)) throw new Error(`The server returned an unexpected ${label} list.`)
  return values
}

const options = (session, updateSession) => ({ session, updateSession })

export async function getSystemDashboardData(session, updateSession) {
  const [summary, usersResponse] = await Promise.all([
    adminRequest('/search/system-dashboard/', options(session, updateSession)),
    adminRequest('/accounts/admin/users/', options(session, updateSession)),
  ])
  return {
    summary,
    hospitals: asList(summary.hospitals, 'hospital'),
    users: asList(usersResponse, 'user'),
  }
}

export function updateHospitalReview(hospitalId, values, session, updateSession) {
  return adminRequest(`/hospitals/${hospitalId}/`, {
    ...options(session, updateSession), method: 'PATCH', body: values,
  })
}

export function updateUserStatus(userId, isActive, session, updateSession) {
  return adminRequest(`/accounts/admin/users/${userId}/`, {
    ...options(session, updateSession), method: 'PATCH', body: { is_active: isActive },
  })
}
