// The last few generations, at the bottom of SCR-20.

import { useNavigate } from 'react-router-dom'

import Button from '../../components/ui/Button.jsx'
import Table from '../../components/ui/Table.jsx'

/** "Routine ready", "Impossible", "Cancelled" — one word per ending. */
export function resultWord(job) {
  if (job.status === 'cancelled') {
    return 'Cancelled'
  }
  if (job.status === 'failed') {
    return 'Failed'
  }
  if (job.status !== 'finished') {
    return 'Running'
  }
  if (job.outcome === 'infeasible') {
    return 'Impossible'
  }
  if (job.outcome === 'no_solution') {
    return 'Nothing found in time'
  }
  return 'Routine ready'
}

export default function RecentRuns({ jobs }) {
  const navigate = useNavigate()

  if (!jobs || jobs.length === 0) {
    return null
  }

  const columns = [
    {
      key: 'created_at',
      title: 'When',
      render: (row) => new Date(row.created_at).toLocaleString('en-GB'),
    },
    { key: 'kind', title: 'Kind', render: (row) => (row.kind === 'generate' ? 'Generate' : row.kind) },
    { key: 'result', title: 'Result', render: resultWord },
    {
      key: 'time',
      title: 'Time',
      render: (row) => (row.elapsed_seconds === null ? '—' : `${row.elapsed_seconds} s`),
    },
    {
      key: 'routine',
      title: 'Routine',
      render: (row) =>
        row.result_version_id ? (
          <Button variant="ghost" onClick={() => navigate(`/app/routines/${row.result_version_id}`)}>
            Open
          </Button>
        ) : (
          '—'
        ),
    },
  ]

  return (
    <section className="rounded-control border border-border bg-surface">
      <h2 className="border-b border-border px-3 py-2 text-section font-semibold text-text">
        Recent runs
      </h2>
      <Table columns={columns} rows={jobs} caption="The last few generations" />
    </section>
  )
}
