import { useCallback, useEffect, useMemo, useState } from 'react'
import { api } from '../services/api'
import { AuthContext } from './contextValue'

const TOKEN_STORAGE_KEY = 'access_token'

function readStoredToken() {
  try {
    return window.sessionStorage.getItem(TOKEN_STORAGE_KEY)
  } catch {
    return null
  }
}

function writeStoredToken(token) {
  try {
    window.sessionStorage.setItem(TOKEN_STORAGE_KEY, token)
  } catch {
    // Ignore storage errors if sessionStorage is unavailable.
  }
}

function clearStoredToken() {
  try {
    window.sessionStorage.removeItem(TOKEN_STORAGE_KEY)
  } catch {
    // Ignore storage errors if sessionStorage is unavailable.
  }
}

export function AuthProvider({ children }) {
  const [accessToken, setAccessToken] = useState(() => readStoredToken())
  const [user, setUser] = useState(null)
  const [isLoading, setIsLoading] = useState(() => Boolean(readStoredToken()))

  useEffect(() => {
    const storedToken = readStoredToken()
    if (!storedToken) return undefined

    let cancelled = false

    async function restoreSession() {
      try {
        const profile = await api.get('/users/me', {
          headers: { Authorization: `Bearer ${storedToken}` },
        })
        if (!cancelled) {
          setAccessToken(storedToken)
          setUser(profile)
        }
      } catch {
        if (!cancelled) {
          clearStoredToken()
          setAccessToken(null)
          setUser(null)
        }
      } finally {
        if (!cancelled) setIsLoading(false)
      }
    }

    restoreSession()
    return () => { cancelled = true }
  }, [])

  const signIn = useCallback((tokenResponse, profile) => {
    writeStoredToken(tokenResponse.access_token)
    setAccessToken(tokenResponse.access_token)
    setUser(profile)
    setIsLoading(false)
  }, [])

  const signOut = useCallback(() => {
    clearStoredToken()
    setAccessToken(null)
    setUser(null)
    setIsLoading(false)
  }, [])

  const value = useMemo(() => ({
    accessToken,
    user,
    isLoading,
    isAuthenticated: Boolean(accessToken && user),
    signIn,
    signOut,
  }), [accessToken, isLoading, signIn, signOut, user])

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

