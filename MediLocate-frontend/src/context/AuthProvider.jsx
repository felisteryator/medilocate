import { useCallback, useEffect, useState } from 'react'
import { getAccountProfile, loginAccount, logoutAccount } from '../services/authService.js'
import { SESSION_STORAGE_KEY } from '../services/api.js'
import { AuthContext } from './AuthContext.js'

function readSavedSession() {
  try {
    const saved = JSON.parse(sessionStorage.getItem(SESSION_STORAGE_KEY) || 'null')
    if (saved && !saved.user?.role) {
      sessionStorage.removeItem(SESSION_STORAGE_KEY)
      return null
    }
    return saved
  } catch {
    return null
  }
}

export function AuthProvider({ children }) {
  const [session, setSession] = useState(readSavedSession)

  useEffect(() => {
    function handleSessionUpdated(event) {
      setSession(event.detail)
    }
    function handleSessionExpired() {
      setSession(null)
    }

    window.addEventListener('medilocate:session-updated', handleSessionUpdated)
    window.addEventListener('medilocate:session-expired', handleSessionExpired)
    return () => {
      window.removeEventListener('medilocate:session-updated', handleSessionUpdated)
      window.removeEventListener('medilocate:session-expired', handleSessionExpired)
    }
  }, [])

  async function login(username, password) {
    const tokens = await loginAccount(username, password)
    const user = await getAccountProfile(tokens.access)
    const nextSession = { ...tokens, user, username: user.username }
    try {
      sessionStorage.setItem(SESSION_STORAGE_KEY, JSON.stringify(nextSession))
    } catch {
      // Keep the login usable for this page session if browser storage is unavailable.
    }
    setSession(nextSession)
    return user
  }

  async function logout() {
    const currentSession = session
    try {
      if (currentSession?.access && currentSession?.refresh) {
        await logoutAccount(currentSession.access, currentSession.refresh)
      }
    } finally {
      try {
        sessionStorage.removeItem(SESSION_STORAGE_KEY)
      } catch {
        // The in-memory session is still cleared when browser storage is unavailable.
      }
      setSession(null)
    }
  }

  const updateSession = useCallback((nextSession) => {
    try {
      sessionStorage.setItem(SESSION_STORAGE_KEY, JSON.stringify(nextSession))
    } catch {
      // Keep the updated credentials in memory for this page session.
    }
    setSession(nextSession)
  }, [])

  return <AuthContext.Provider value={{ session, login, logout, updateSession }}>{children}</AuthContext.Provider>
}
