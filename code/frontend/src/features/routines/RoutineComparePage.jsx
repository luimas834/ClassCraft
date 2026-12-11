import { Link, useSearchParams } from 'react-router-dom'

import { useRoutineCompare, useRoutines } from '../../api/routines.js'
import Button from '../../components/ui/Button.jsx'
import ErrorState from '../../components/ui/ErrorState.jsx'
import PageHeader from '../../components/ui/PageHeader.jsx'
import Skeleton from '../../components/ui/Skeleton.jsx'

function Position({ value }) {
  if (!value) return <span className="text-muted">Unplaced</span>
  return (
    <span>
      {value.day || '—'} · Period {value.period ?? '—'} · {value.room || 'No room'}
    </span>
  )
}

export default function RoutineComparePage() {
  const [params] = useSearchParams()
  const a = params.get('a')
  const b = params.get('b')
  const comparison = useRoutineCompare(a, b)
  const routines = useRoutines()

  const nameOf = (id) => {
    const routine = routines.data?.find((item) => String(item.id) === String(id))
    return routine ? `${routine.name} (v${routine.number})` : `Version ${id}`
  }

  if (!a || !b || a === b) {
    return (
      <div>
        <PageHeader title="Compare routines" />
        <ErrorState message="Choose two different routine versions to compare." />
        <Link className="text-brand-700 hover:underline" to="/app/routines">
          Back to routines
        </Link>
      </div>
    )
  }

  if (comparison.isPending) {
    return <div><PageHeader title="Compare routines" /><Skeleton className="h-64" /></div>
  }

  if (comparison.isError) {
    return (
      <div>
        <PageHeader title="Compare routines" />
        <ErrorState message="Could not compare these routines." onRetry={comparison.refetch} />
        <Link className="text-brand-700 hover:underline" to="/app/routines">
          Back to routines
        </Link>
      </div>
    )
  }

  const result = comparison.data

  return (
    <div className="space-y-4">
      <PageHeader title="Compare routines">
        <Link to="/app/routines">
          <Button variant="secondary">Back to routines</Button>
        </Link>
      </PageHeader>

      <div className="grid gap-3 sm:grid-cols-2">
        <div className="rounded-control border border-border bg-surface p-4">
          <p className="text-small text-muted">Version A</p>
          <p className="font-semibold">{nameOf(a)}</p>
        </div>
        <div className="rounded-control border border-border bg-surface p-4">
          <p className="text-small text-muted">Version B</p>
          <p className="font-semibold">{nameOf(b)}</p>
        </div>
      </div>

      <div className="grid gap-3 sm:grid-cols-3">
        <div className="rounded-control border border-border bg-surface p-4">
          <p className="text-small text-muted">Changed cards</p>
          <p className="text-section font-semibold">{result.moved_count}</p>
        </div>
        <div className="rounded-control border border-border bg-surface p-4">
          <p className="text-small text-muted">Unchanged cards</p>
          <p className="text-section font-semibold">{result.same_count}</p>
        </div>
        <div className="rounded-control border border-border bg-surface p-4">
          <p className="text-small text-muted">Only in one version</p>
          <p className="text-section font-semibold">
            {result.only_in_a.length + result.only_in_b.length}
          </p>
        </div>
      </div>

      <section className="overflow-hidden rounded-control border border-border bg-surface">
        <h2 className="border-b border-border px-4 py-3 font-semibold">Placement changes</h2>
        {result.moved.length === 0 ? (
          <p className="p-4 text-body text-muted">No placement changes between these versions.</p>
        ) : (
          <div className="divide-y divide-border">
            {result.moved.map((item) => (
              <div key={item.card_id} className="grid gap-2 p-4 lg:grid-cols-[1fr_1fr_1fr]">
                <div>
                  <p className="font-medium">{item.label}</p>
                  <p className="text-small text-muted">Card #{item.card_id}</p>
                </div>
                <div className="text-body">
                  <p className="text-small text-muted">Version A</p>
                  <Position value={item.before} />
                </div>
                <div className="text-body">
                  <p className="text-small text-muted">Version B</p>
                  <Position value={item.after} />
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      {(result.only_in_a.length > 0 || result.only_in_b.length > 0) && (
        <div className="grid gap-4 lg:grid-cols-2">
          <section className="rounded-control border border-border bg-surface p-4">
            <h2 className="mb-3 font-semibold">Only in Version A</h2>
            {result.only_in_a.length ? (
              <ul className="list-inside list-disc space-y-2 text-body">
                {result.only_in_a.map((item) => (
                  <li key={item.card_id}>{item.label}</li>
                ))}
              </ul>
            ) : <p className="text-small text-muted">No unique cards.</p>}
          </section>
          <section className="rounded-control border border-border bg-surface p-4">
            <h2 className="mb-3 font-semibold">Only in Version B</h2>
            {result.only_in_b.length ? (
              <ul className="list-inside list-disc space-y-2 text-body">
                {result.only_in_b.map((item) => (
                  <li key={item.card_id}>{item.label}</li>
                ))}
              </ul>
            ) : <p className="text-small text-muted">No unique cards.</p>}
          </section>
        </div>
      )}
    </div>
  )
}
