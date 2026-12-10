import { authenticatedRequest } from './authenticatedApi.js'
import { createEquipment, deleteEquipment, listEquipment, updateEquipment } from './equipmentService.js'
import { createFacility, deleteFacility, listFacilities, updateFacility } from './facilityService.js'
import { createService, deleteService, listServices, updateService } from './serviceService.js'

export async function adminRequest(path, { session, method = 'GET', body } = {}) {
  return authenticatedRequest(path, { session, method, data: body })
}

function list(data, label) {
  const values = Array.isArray(data) ? data : data.results
  if (!Array.isArray(values)) throw new Error(`The server returned an unexpected ${label} list.`)
  return values
}

const options = (session) => ({ session })

export async function getMyHospital(session) {
  try {
    return await adminRequest('/hospitals/mine/', options(session))
  } catch (error) {
    if (error.status === 404) return null
    throw error
  }
}

export function updateHospitalProfile(values, session) {
  return adminRequest('/hospitals/mine/', { ...options(session), method: 'PATCH', body: values })
}

export async function getHospitalResources(hospitalId, session) {
  const [facilitiesData, equipmentData, servicesData, updatesData] = await Promise.all([
    listFacilities(hospitalId, session),
    listEquipment(hospitalId, session),
    listServices(hospitalId, session),
    adminRequest(`/hospitals/${hospitalId}/updates/`, options(session)),
  ])
  return {
    facilities: list(facilitiesData, 'facility'),
    equipment: list(equipmentData, 'equipment'),
    services: list(servicesData, 'service'),
    updates: list(updatesData, 'availability update'),
  }
}

export function createCapability(hospitalId, type, values, session) {
  const actions = { facilities: createFacility, equipment: createEquipment, services: createService }
  return actions[type](hospitalId, values, session)
}

export function updateCapability(hospitalId, type, itemId, values, session) {
  const actions = { facilities: updateFacility, equipment: updateEquipment, services: updateService }
  return actions[type](hospitalId, itemId, values, session)
}

export function deleteCapability(hospitalId, type, itemId, session) {
  const actions = { facilities: deleteFacility, equipment: deleteEquipment, services: deleteService }
  return actions[type](hospitalId, itemId, session)
}
