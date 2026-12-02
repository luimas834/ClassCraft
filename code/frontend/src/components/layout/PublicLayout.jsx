// The frame around the pages anyone may see.
//
// Students need no account, so this header carries the names of the
// institution, the department and the semester, and nothing else but a small
// sign-in link for staff (Part 7.3).

import { Link, Outlet } from 'react-router-dom'

import { labels } from '../../lib/labels.js'

export default function PublicLayout() {
  return (
    <div className="min-h-screen bg-page">
      <header className="border-b border-border bg-surface px-4 py-3">
        <div className="mx-auto flex max-w-6xl items-center gap-4">
          <div>
            <p className="text-detail text-muted">{labels.institution}</p>
            <p className="text-public font-semibold text-text">{labels.department}</p>
            <p className="text-body text-muted">{labels.semester}</p>
          </div>
          <Link
            to="/login"
            className="ml-auto text-body text-brand-700 underline hover:text-brand-600"
          >
            Staff sign in
          </Link>
        </div>
      </header>

      <main className="mx-auto max-w-6xl p-4">
        <Outlet />
      </main>
    </div>
  )
}
