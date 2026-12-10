import { authenticatedRequest } from './authenticatedApi.js'

const pathFor = (hospitalId) => `/hospitals/${hospitalId}/facilities/`

export async function listFacilities(hospitalId, session) {
  return authenticatedRequest(pathFor(hospitalId), { session })
}

export function createFacility(hospitalId, values, session) {
  return authenticatedRequest(pathFor(hospitalId), { session, method: 'POST', data: values })
}

export function updateFacility(hospitalId, facilityId, values, session) {
  return authenticatedRequest(`${pathFor(hospitalId)}${facilityId}/`, { session, method: 'PATCH', data: values })
}

export function deleteFacility(hospitalId, facilityId, session) {
  return authenticatedRequest(`${pathFor(hospitalId)}${facilityId}/`, { session, method: 'DELETE' })
}
