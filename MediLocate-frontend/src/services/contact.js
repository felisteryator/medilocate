import { api, throwApiError } from './api.js'

export async function sendContactInquiry(values) {
  try {
    const response = await api.post('/search/contact/', values)
    return response.data
  } catch (error) {
    throwApiError(error, 'Your message could not be sent. Please try again.')
  }
}
