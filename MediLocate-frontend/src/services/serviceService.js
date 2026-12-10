import { authenticatedRequest } from './authenticatedApi.js'

const pathFor = (hospitalId) => `/hospitals/${hospitalId}/services/`

export async function listServices(hospitalId, session) {
  return authenticatedRequest(pathFor(hospitalId), { session })
}

export function createService(hospitalId, values, session) {
  return authenticatedRequest(pathFor(hospitalId), { session, method: 'POST', data: values })
}

export function updateService(hospitalId, serviceId, values, session) {
  return authenticatedRequest(`${pathFor(hospitalId)}${serviceId}/`, { session, method: 'PATCH', data: values })
}

export function deleteService(hospitalId, serviceId, session) {
  return authenticatedRequest(`${pathFor(hospitalId)}${serviceId}/`, { session, method: 'DELETE' })
}
