import { api, throwApiError } from './api.js'

export { API_BASE_URL } from './api.js'

function listFromResponse(data, label) {
  const items = Array.isArray(data) ? data : data.results
  if (!Array.isArray(items)) throw new Error(`The server returned an unexpected ${label} list.`)
  return items
}

async function get(path, options = {}, fallback = 'Hospital information could not be loaded.') {
  try {
    const response = await api.get(path, { signal: options.signal, params: options.params })
    return response.data
  } catch (error) {
    if (error.response?.status === 404 && path.startsWith('/hospitals/')) {
      throw new Error('This hospital could not be found.')
    }
    throwApiError(error, fallback)
  }
}

// One search for the homepage: free text, care needs, county and location
// can be used alone or together. An empty search lists every approved hospital.
export async function searchHospitals({ q = '', needs = [], region = '', location = null } = {}, { signal } = {}) {
  const params = new URLSearchParams()
  if (q.trim()) params.set('q', q.trim())
  for (const need of needs) params.append('needs', need)
  if (region) params.set('region', region)
  if (location) {
    params.set('latitude', location.latitude)
    params.set('longitude', location.longitude)
  }

  const results = await get('/search/hospitals/', { signal, params }, 'Hospital search could not be completed.')
  if (!Array.isArray(results)) throw new Error('The server returned an unexpected hospital search result.')
  return results.map((result) => ({ ...result, id: result.hospital_id, is_verified: true }))
}

export async function getCareNeeds({ signal } = {}) {
  const data = await get('/search/needs/', { signal }, 'Care options could not be loaded.')
  if (!Array.isArray(data?.needs) || !Array.isArray(data?.categories)) {
    throw new Error('The server returned unexpected care options.')
  }
  return data
}

export async function getHospitalDetails(hospitalId, { signal } = {}) {
  const encodedId = encodeURIComponent(hospitalId)
  const [hospital, facilitiesResponse, equipmentResponse, servicesResponse] = await Promise.all([
    get(`/hospitals/${encodedId}/`, { signal }),
    get(`/hospitals/${encodedId}/facilities/`, { signal }),
    get(`/hospitals/${encodedId}/equipment/`, { signal }),
    get(`/hospitals/${encodedId}/services/`, { signal }),
  ])

  return {
    hospital,
    facilities: listFromResponse(facilitiesResponse, 'facility'),
    equipment: listFromResponse(equipmentResponse, 'equipment'),
    services: listFromResponse(servicesResponse, 'service'),
  }
}
