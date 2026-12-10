import { authenticatedRequest } from './authenticatedApi.js'

const pathFor = (hospitalId) => `/hospitals/${hospitalId}/equipment/`

export async function listEquipment(hospitalId, session) {
  return authenticatedRequest(pathFor(hospitalId), { session })
}

export function createEquipment(hospitalId, values, session) {
  return authenticatedRequest(pathFor(hospitalId), { session, method: 'POST', data: values })
}

export function updateEquipment(hospitalId, equipmentId, values, session) {
  return authenticatedRequest(`${pathFor(hospitalId)}${equipmentId}/`, { session, method: 'PATCH', data: values })
}

export function deleteEquipment(hospitalId, equipmentId, session) {
  return authenticatedRequest(`${pathFor(hospitalId)}${equipmentId}/`, { session, method: 'DELETE' })
}
