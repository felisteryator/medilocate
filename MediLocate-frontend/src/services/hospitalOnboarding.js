import { api, throwApiError } from './api.js'
import { authenticatedRequest } from './authenticatedApi.js'

export async function submitHospitalApplication(values, documents) {
  const body = new FormData()
  body.append('application', JSON.stringify(values))
  const manifest = documents.map(({ documentType, label, file }, index) => {
    const fileKey = `file_${index}`
    body.append(fileKey, file)
    return { document_type: documentType, label, file_key: fileKey }
  })
  body.append('documents', JSON.stringify(manifest))
  try {
    const { data } = await api.post('/search/hospital-applications/', body, { skipAuth: true })
    return data
  } catch (error) {
    throwApiError(error, 'The hospital application could not be submitted.')
  }
}

export async function trackHospitalApplication(reference, accessCode) {
  try {
    const { data } = await api.post('/search/hospital-applications/track/', { reference, access_code: accessCode }, { skipAuth: true })
    return data
  } catch (error) {
    throwApiError(error, 'The application could not be found.')
  }
}

export async function replaceApplicationDocument(reference, accessCode, documentType, file) {
  const body = new FormData()
  body.append('access_code', accessCode)
  body.append('document_type', documentType)
  body.append('file', file)
  try {
    const { data } = await api.post(`/search/hospital-applications/${encodeURIComponent(reference)}/documents/`, body, { skipAuth: true })
    return data
  } catch (error) {
    throwApiError(error, 'The replacement document could not be uploaded.')
  }
}

export function listHospitalApplications(session, statusFilter = '') {
  const query = statusFilter ? `?status=${encodeURIComponent(statusFilter)}` : ''
  return authenticatedRequest(`/search/admin/hospital-applications/${query}`, { session })
}

export function getHospitalApplication(id, session) {
  return authenticatedRequest(`/search/admin/hospital-applications/${id}/`, { session })
}

export function updateApplicationStatus(id, values, session) {
  return authenticatedRequest(`/search/admin/hospital-applications/${id}/status/`, { session, method: 'POST', data: values })
}

export function recordRegulatoryCheck(id, values, session) {
  return authenticatedRequest(`/search/admin/hospital-applications/${id}/regulatory-check/`, { session, method: 'POST', data: values })
}

export function reviewApplicationDocument(id, values, session) {
  return authenticatedRequest(`/search/admin/hospital-applications/documents/${id}/review/`, { session, method: 'POST', data: values })
}

export function approveHospitalApplication(id, notes, session) {
  return authenticatedRequest(`/search/admin/hospital-applications/${id}/approve/`, { session, method: 'POST', data: { notes } })
}

export function inviteHospitalAdmin(id, session) {
  return authenticatedRequest(`/search/admin/hospital-applications/${id}/invite/`, { session, method: 'POST', data: {} })
}

export async function downloadApplicationDocument(id, session, filename) {
  try {
    const response = await api.get(`/search/admin/hospital-applications/documents/${id}/download/`, {
      authRequired: true,
      headers: session?.access ? { Authorization: `Bearer ${session.access}` } : undefined,
      responseType: 'blob',
    })
    const url = URL.createObjectURL(response.data)
    const link = document.createElement('a')
    link.href = url
    link.download = filename
    document.body.append(link)
    link.click()
    link.remove()
    URL.revokeObjectURL(url)
  } catch (error) {
    throwApiError(error, 'The document could not be downloaded.')
  }
}

export async function activateHospitalInvitation(values) {
  try {
    const { data } = await api.post('/accounts/invitations/activate/', values, { skipAuth: true })
    return data
  } catch (error) {
    throwApiError(error, 'The invitation could not be activated.')
  }
}
