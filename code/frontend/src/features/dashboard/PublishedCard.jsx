// The card that says which routine everybody can see (SCR-10).
//
// It turns amber when the published routine no longer fits the data — a
// teacher went on leave, a room was taken away — and then offers Repair
// instead of Open.

import { AlertTriangle, Check } from 'lucide-react'
import { useNavigate } from 'react-router-dom'

import Button from '../../components/ui/Button.jsx'
import { cn } from '../../lib/cn.js'
import { shortDate } from '../../lib/dates.js'

export default function PublishedCard({ published }) {
  const navigate = useNavigate()

  if (!published) {
    return (
      <section className="rounded-control border border-border bg-surface p-3">
        <h2 className="text-section font-semibold text-text">Published routine</h2>
        <p className="mt-1 text-body text-muted">Nothing is published yet.</p>
      </section>
    )
  }

  const stale = published.problems_now > 0

  return (
    <section
      className={cn(
        'rounded-control border p-3',
        stale ? 'border-warning-bg bg-warning-bg' : 'border-border bg-surface',
      )}
    >
      <h2 className="text-section font-semibold text-text">Published routine</h2>
      <p className="mt-1 text-body font-medium text-text">{published.name}</p>
      <p className="text-detail text-muted">
        Published {shortDate(published.published_at) ?? '—'}
        {published.published_by ? ` by ${published.published_by}` : ''}
      </p>

      <p className={cn('mt-1 flex items-center gap-1 text-body', stale ? 'text-warning' : 'text-success')}>
        {stale ? (
          <>
            <AlertTriangle size={16} aria-hidden="true" />
            {published.problems_now} problems after data changes
          </>
        ) : (
          <>
            <Check size={16} aria-hidden="true" />
            Fits the current data
          </>
        )}
      </p>

      <div className="mt-2 flex flex-wrap gap-2">
        {stale ? (
          <Button variant="primary" onClick={() => navigate('/app/repair')}>
            Repair
          </Button>
        ) : (
          <Button onClick={() => navigate(`/app/routines/${published.id}`)}>Open</Button>
        )}
        <a
          href="/"
          target="_blank"
          rel="noreferrer"
          className="inline-flex h-control items-center rounded-control border border-border
                     bg-surface px-3 text-body text-text hover:bg-page"
        >
          View public page
        </a>
      </div>
    </section>
  )
}
