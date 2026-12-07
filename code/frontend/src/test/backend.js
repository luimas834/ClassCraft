// A pretend backend for the tests.
//
// The real one needs Postgres and a signed cookie, which a unit test has no
// business starting. This answers the few addresses a screen asks for, in the
// shapes of Part 6, and records what was sent so a test can check it.

import { vi } from 'vitest'

function answer(status, body) {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: async () => body,
  }
}

/** Install the pretend backend.
 *
 * `handlers` maps "GET /teachers" to { status, body }, or to a function that
 * receives { body, query } and returns the same. Anything not listed answers
 * 404, which is what a forgotten handler should look like.
 */
export function installBackend(handlers) {
  const calls = []

  vi.stubGlobal(
    'fetch',
    vi.fn(async (address, options = {}) => {
      const method = options.method ?? 'GET'
      const withoutPrefix = String(address).replace('/api/v1', '')
      const [path, search] = withoutPrefix.split('?')
      const query = Object.fromEntries(new URLSearchParams(search ?? ''))
      const body = options.body ? JSON.parse(options.body) : null

      calls.push({ method, path, query, body })

      const handler = handlers[`${method} ${path}`]
      if (!handler) {
        return answer(404, { error: { code: 'not_found', message: 'This was not found.' } })
      }

      const result = typeof handler === 'function' ? handler({ body, query }) : handler
      return answer(result.status ?? 200, result.body ?? null)
    }),
  )

  return calls
}

/** One signed-in person, in the shape of GET /auth/me. */
export function someone(extra = {}) {
  return {
    id: 1,
    email: 'committee@example.test',
    full_name: 'Routine Committee',
    role: 'committee',
    teacher_id: null,
    must_change_password: false,
    ...extra,
  }
}

/** The empty answer of a list endpoint. */
export function emptyPage() {
  return { items: [], total: 0, page: 1, page_size: 25 }
}

/** One page of a list endpoint. */
export function pageOf(items) {
  return { items, total: items.length, page: 1, page_size: 25 }
}

/** The header names the public pages print. */
export function publicInfo(extra = {}) {
  return {
    institution_name: 'Islamic University of Technology',
    department_name: 'Computer Science and Engineering (CSE)',
    semester_name: 'Winter 2026',
    week_a_label: 'Week A',
    week_b_label: 'Week B',
    has_published: false,
    published_at: null,
    ...extra,
  }
}

/** A dashboard with nothing entered yet, which shows the welcome panel. */
export function emptyDashboard(extra = {}) {
  return {
    counts: { teachers: 0, rooms: 0, classes: 0, courses: 0, lessons: 0, cards: 0 },
    needs_confirmation: 0,
    availability: { submitted: 0, total: 0, window_open: false, deadline: null },
    last_check: null,
    active_job: null,
    latest_draft: null,
    published: null,
    steps: [],
    recent_activity: [],
    ...extra,
  }
}
