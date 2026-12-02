// The four requests that decide who is using the app (Part 6.2).

import { api } from './client.js'

/** Who the session cookie belongs to, or null when nobody is signed in.
 *
 * A 401 here is a normal answer, not a fault: it is what the backend says to a
 * visitor who has never signed in, and the public page must still open.
 */
export async function getMe() {
  try {
    return await api.get('/auth/me')
  } catch (error) {
    if (error.status === 401) {
      return null
    }
    throw error
  }
}

export function signIn({ email, password }) {
  return api.post('/auth/login', { email, password })
}

export function signOut() {
  return api.post('/auth/logout')
}

export function changePassword({ currentPassword, newPassword }) {
  return api.post('/auth/change-password', {
    current_password: currentPassword,
    new_password: newPassword,
  })
}
