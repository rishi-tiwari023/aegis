import { useEffect, useState } from 'react'
import AuthContext from './context.js'
import { AUTH_INVALID_EVENT, AUTH_TOKEN_KEY } from './session.js'

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => localStorage.getItem(AUTH_TOKEN_KEY))

  useEffect(() => {
    function syncSession(event) {
      if (event.type === 'storage' && event.key !== AUTH_TOKEN_KEY) {
        return
      }

      setToken(localStorage.getItem(AUTH_TOKEN_KEY))
    }

    window.addEventListener('storage', syncSession)
    window.addEventListener(AUTH_INVALID_EVENT, syncSession)

    return () => {
      window.removeEventListener('storage', syncSession)
      window.removeEventListener(AUTH_INVALID_EVENT, syncSession)
    }
  }, [])

  function signIn(accessToken) {
    localStorage.setItem(AUTH_TOKEN_KEY, accessToken)
    setToken(accessToken)
  }

  function signOut() {
    localStorage.removeItem(AUTH_TOKEN_KEY)
    setToken(null)
  }

  return (
    <AuthContext.Provider value={{ isAuthenticated: Boolean(token), signIn, signOut }}>
      {children}
    </AuthContext.Provider>
  )
}
