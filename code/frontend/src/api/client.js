// The one door to the backend.
//
// No component calls fetch by itself. Everything goes through here, so the
// session cookie, the address prefix and the error shape of Part 3.2 are
// written down once instead of on every screen.

// Every endpoint of the API lives under this prefix (Part 6).
const BASE = '/api/v1'

/** An error the backend meant to send, in the shape of Part 3.2.
 *
 * `code` is the machine word ("conflict", "in_use"), `message` the sentence to
 * show, and `fields` maps a form field to its own message so a form can mark
 * the box that is wrong.
 */
export class ApiError extends Error {
  constructor({ status, code, message, fields }) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
    this.fields = fields ?? {}
  }
}

// What to do when the backend says "no usable session". The app registers a
// handler at start; until then a 401 is only thrown.
let unauthorizedHandler = null

/** Tell the client what to do when a session has ended. */
export function onUnauthorized(handler) {
  unauthorizedHandler = handler
}

// Signing in is allowed to answer 401: that is a wrong password, not a session
// that ended, so it must not send the user to the sign-in page twice.
function isSignIn(path) {
  return path === '/auth/login'
}

async function readError(response) {
  // A crash, a proxy or a timeout can answer with something that is not our
  // JSON. The user still gets a sentence rather than a blank screen.
  let body = null
  try {
    body = await response.json()
  } catch {
    body = null
  }

  const error = body && body.error ? body.error : {}
  return new ApiError({
    status: response.status,
    code: error.code ?? 'server_error',
    message: error.message ?? 'Something went wrong. Please try again.',
    fields: error.fields,
  })
}

async function request(method, path, { body, query, signal } = {}) {
  const address = new URL(`${BASE}${path}`, window.location.origin)
  if (query) {
    Object.entries(query).forEach(([key, value]) => {
      // A filter that is not set must not appear in the address at all.
      if (value !== undefined && value !== null && value !== '') {
        address.searchParams.set(key, String(value))
      }
    })
  }

  const isUpload = body instanceof FormData
  let response

  try {
    response = await fetch(address.pathname + address.search, {
      method,
      // The session is an httpOnly cookie, so it must travel with the request.
      credentials: 'include',
      headers: isUpload || body === undefined ? undefined : { 'Content-Type': 'application/json' },
      body: isUpload ? body : body === undefined ? undefined : JSON.stringify(body),
      signal,
    })
  } catch {
    // The server was never reached: no status, no body.
    throw new ApiError({
      status: 0,
      code: 'network_error',
      message: 'Could not reach the server. Check your connection.',
    })
  }

  if (response.status === 401 && !isSignIn(path) && unauthorizedHandler) {
    unauthorizedHandler()
  }

  if (!response.ok) {
    throw await readError(response)
  }

  // 204 means "done, nothing to read": a logout or a delete.
  if (response.status === 204) {
    return null
  }

  return response.json()
}

export const api = {
  get: (path, options) => request('GET', path, options),
  post: (path, body, options) => request('POST', path, { ...options, body }),
  put: (path, body, options) => request('PUT', path, { ...options, body }),
  patch: (path, body, options) => request('PATCH', path, { ...options, body }),
  delete: (path, options) => request('DELETE', path, options),
  // A file goes up as FormData, so the browser sets the boundary itself.
  upload: (path, formData, options) => request('POST', path, { ...options, body: formData }),
}
