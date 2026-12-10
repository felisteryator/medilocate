import { api, getApiErrorMessage } from './api.js'

export class AuthenticatedApiError extends Error {
  constructor(message, status) {
    super(message)
    this.status = status
  }
}

export async function authenticatedRequest(path, { session, method = 'GET', data } = {}) {
  try {
    const response = await api.request({
      url: path,
      method,
      data,
      authRequired: true,
      headers: session?.access ? { Authorization: `Bearer ${session.access}` } : undefined,
    })
    return response.status === 204 ? null : response.data
  } catch (error) {
    throw new AuthenticatedApiError(
      getApiErrorMessage(error, 'The request could not be completed.'),
      error.response?.status,
    )
  }
}
