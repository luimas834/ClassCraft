// The guard around a group of pages.
//
// It answers one question before the page is drawn: may this person see it?
// Hiding a page here is only a convenience. Every endpoint checks the role
// again on the server, so this is not what keeps the data safe.

import { Navigate, Outlet, useLocation } from 'react-router-dom'

import { useAuth } from './AuthProvider.jsx'
import { NoAccessPage } from '../features/errors/ErrorPages.jsx'

// The sentence of SCR-04 that names the people a page is for.
const AUDIENCE = {
  committee: 'This page is for the routine committee.',
  teacher: 'This page is for teachers.',
}

export default function RequireRole({ role }) {
  const { user } = useAuth()
  const location = useLocation()

  // Nobody is signed in: ask them to, and remember where they were going.
  if (!user) {
    return (
      <Navigate
        to="/login"
        replace
        state={{ from: location.pathname + location.search }}
      />
    )
  }

  // A temporary password must be replaced before anything else is opened.
  if (user.must_change_password) {
    return <Navigate to="/account/password" replace />
  }

  if (user.role !== role) {
    return <NoAccessPage sentence={AUDIENCE[role]} />
  }

  return <Outlet />
}

/** The guard for a page any signed-in person may see, such as SCR-03. */
export function RequireSignedIn() {
  const { user } = useAuth()
  const location = useLocation()

  if (!user) {
    return (
      <Navigate
        to="/login"
        replace
        state={{ from: location.pathname + location.search }}
      />
    )
  }

  return <Outlet />
}
