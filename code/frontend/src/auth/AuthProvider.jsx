// Remembers who is signed in, for the whole app.
//
// The browser never holds a password or a token in JavaScript: the session is
// an httpOnly cookie that only the server can read. All this file knows is the
// answer to one question, "who am I?", which it asks once when the app starts.

import { useQuery, useQueryClient } from '@tanstack/react-query'
import { createContext, useCallback, useContext, useEffect, useMemo } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'

import { getMe, signIn as signInRequest, signOut as signOutRequest } from '../api/auth.js'
import { onUnauthorized } from '../api/client.js'
import Spinner from '../components/ui/Spinner.jsx'

// The sentence Part 7.5 asks for when a session ends while someone is working.
export const SESSION_ENDED = 'Your session has ended. Please sign in again.'

export const ME_KEY = ['auth', 'me']

const AuthContext = createContext(null)

/** Where a signed-in person belongs when no particular page was asked for. */
export function homeFor(user) {
  return user && user.role === 'teacher' ? '/teacher' : '/app'
}

export function AuthProvider({ children }) {
  const queryClient = useQueryClient()
  const navigate = useNavigate()
  const location = useLocation()

  const { data: user, isPending } = useQuery({
    queryKey: ME_KEY,
    queryFn: getMe,
    // The answer is kept until a sign-in or a sign-out replaces it.
    staleTime: Infinity,
    retry: false,
  })

  const signIn = useCallback(
    async (credentials) => {
      const signedIn = await signInRequest(credentials)
      queryClient.setQueryData(ME_KEY, signedIn)
      return signedIn
    },
    [queryClient],
  )

  const signOut = useCallback(async () => {
    try {
      await signOutRequest()
    } finally {
      // Whatever the server answered, this browser is no longer signed in.
      queryClient.setQueryData(ME_KEY, null)
      queryClient.clear()
      navigate('/', { replace: true })
    }
  }, [navigate, queryClient])

  // When any request answers 401 the session has ended. The page that was open
  // is remembered, so sign-in can come straight back to it.
  useEffect(() => {
    onUnauthorized(() => {
      if (!queryClient.getQueryData(ME_KEY)) {
        // Nobody was signed in, so nothing ended: this is a visitor.
        return
      }
      queryClient.setQueryData(ME_KEY, null)
      navigate('/login', {
        replace: true,
        state: { notice: SESSION_ENDED, from: location.pathname + location.search },
      })
    })

    return () => onUnauthorized(null)
  }, [location.pathname, location.search, navigate, queryClient])

  const value = useMemo(
    () => ({ user: user ?? null, signIn, signOut }),
    [signIn, signOut, user],
  )

  // Until the first answer arrives, no page can know whether to show itself.
  if (isPending) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-page">
        <Spinner className="h-6 w-6 text-brand-600" label="Loading ClassCraft" />
      </div>
    )
  }

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

/** The signed-in person and the two actions, for any component below. */
export function useAuth() {
  const value = useContext(AuthContext)
  if (!value) {
    throw new Error('useAuth was used outside AuthProvider.')
  }
  return value
}
