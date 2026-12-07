// The last five things that happened, so a member returning after a week
// can see what the others did.

import { Link } from 'react-router-dom'

import { shortDate } from '../../lib/dates.js'

export default function ActivityCard({ rows }) {
  return (
    <section className="rounded-control border border-border bg-surface p-3">
      <h2 className="text-section font-semibold text-text">Recent activity</h2>

      {rows && rows.length > 0 ? (
        <ul className="mt-1 space-y-1">
          {rows.map((row) => (
            <li key={row.id} className="text-body text-text">
              <span className="text-muted">{shortDate(row.created_at)} · </span>
              {row.user ? `${row.user}: ` : ''}
              {row.summary}
            </li>
          ))}
        </ul>
      ) : (
        <p className="mt-1 text-body text-muted">Nothing has happened yet.</p>
      )}

      <Link to="/app/activity" className="mt-2 inline-block text-body text-brand-700 hover:underline">
        See all
      </Link>
    </section>
  )
}
