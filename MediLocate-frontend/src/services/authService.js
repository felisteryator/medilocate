import { api, throwApiError } from './api.js'

async function post(path, data, accessToken) {
  try {
    const response = await api.post(`/accounts/${path}`, data, {
      skipAuth: !accessToken,
      authRequired: Boolean(accessToken),
      ...(accessToken ? { headers: { Authorization: `Bearer ${accessToken}` } } : {}),
    })
    return response.data
  } catch (error) {
    throwApiError(error, 'The account request could not be completed.')
  }
}

export function loginAccount(username, password) {
  return post('login/', { username, password })
}

export async function getAccountProfile(accessToken) {
  try {
    const response = await api.get('/accounts/profile/', {
      skipAuth: true,
      headers: { Authorization: `Bearer ${accessToken}` },
    })
    return response.data
  } catch (error) {
    throwApiError(error, 'Could not load your account profile.')
  }
}

export function requestPasswordReset(email) {
  return post('password/reset/', { email })
}

export function confirmPasswordReset(uid, token, newPassword, newPasswordConfirm) {
  return post('password/reset/confirm/', {
    uid,
    token,
    new_password: newPassword,
    new_password_confirm: newPasswordConfirm,
  })
}

export function logoutAccount(accessToken, refreshToken) {
  return post('logout/', { refresh: refreshToken }, accessToken)
}
