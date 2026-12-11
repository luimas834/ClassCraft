import { useMemo, useState } from 'react'

import { useActivity } from '../../api/activity.js'
import { useUsers } from '../../api/users.js'
import ErrorState from '../../components/ui/ErrorState.jsx'
import PageHeader from '../../components/ui/PageHeader.jsx'
import Skeleton from '../../components/ui/Skeleton.jsx'
import { formatDateTime } from '../../lib/format.js'

const KINDS = [
  { value: '', label: 'All' },
  { value: 'routine.published', label: 'Published' },
  { value: 'routine.generated', label: 'Generated' },
  { value: 'repair.accepted', label: 'Repaired' },
  { value: 'import.', label: 'Imported' },
  { value: 'user.,auth.', label: 'Accounts' },
  { value: 'availability.', label: 'Availability' },
  { value: 'settings.,rule.', label: 'Settings and rules' },
]

export default function ActivityPage() {
  const [kind, setKind] = useState('')
  const [userId, setUserId] = useState('')
  const [from, setFrom] = useState('')
  const [to, setTo] = useState('')
  const filters = useMemo(() => ({
    page: 1,
    page_size: 50,
    action: kind || undefined,
    user_id: userId || undefined,
    from: from || undefined,
    to: to || undefined,
  }), [kind, userId, from, to])
  const activity = useActivity(filters)
  const users = useUsers({ page: 1, page_size: 200 })

  return (
    <div>
      <PageHeader title="Activity" />
      <div className="mb-4 grid gap-3 rounded-control border border-border bg-surface p-3 sm:grid-cols-2 lg:grid-cols-4">
        <label className="grid gap-1 text-small">
          Kind
          <select value={kind} onChange={(event) => setKind(event.target.value)} className="h-control rounded-control border border-border bg-surface px-2">
            {KINDS.map((item) => <option key={item.value} value={item.value}>{item.label}</option>)}
          </select>
        </label>
        <label className="grid gap-1 text-small">
          User
          <select value={userId} onChange={(event) => setUserId(event.target.value)} className="h-control rounded-control border border-border bg-surface px-2">
            <option value="">All users</option>
            {(users.data?.items ?? []).map((user) => <option key={user.id} value={user.id}>{user.full_name}</option>)}
          </select>
        </label>
        <label className="grid gap-1 text-small">
          From
          <input type="date" value={from} onChange={(event) => setFrom(event.target.value)} className="h-control rounded-control border border-border bg-surface px-2" />
        </label>
        <label className="grid gap-1 text-small">
          To
          <input type="date" value={to} onChange={(event) => setTo(event.target.value)} className="h-control rounded-control border border-border bg-surface px-2" />
        </label>
      </div>

      {activity.isPending ? (
        <Skeleton className="h-64" />
      ) : activity.isError ? (
        <div className="rounded-control border border-border bg-surface">
          <ErrorState message="Could not load activity." onRetry={activity.refetch} />
        </div>
      ) : activity.data.items.length === 0 ? (
        <div className="rounded-control border border-border bg-surface px-4 py-10 text-center text-body text-muted">
          Nothing has happened yet.
        </div>
      ) : (
        <div className="overflow-x-auto rounded-control border border-border bg-surface">
          <table className="w-full text-left text-body">
            <thead className="border-b border-border bg-page text-small text-muted">
              <tr><th className="px-4 py-3">When</th><th className="px-4 py-3">Who</th><th className="px-4 py-3">What</th></tr>
            </thead>
            <tbody className="divide-y divide-border">
              {activity.data.items.map((row) => (
                <tr key={row.id}>
                  <td className="whitespace-nowrap px-4 py-3 text-muted">{formatDateTime(row.created_at)}</td>
                  <td className="whitespace-nowrap px-4 py-3">{row.user ?? 'System'}</td>
                  <td className="px-4 py-3">{row.summary}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="border-t border-border px-4 py-2 text-small text-muted">
            Showing {activity.data.items.length} of {activity.data.total} activities
          </p>
        </div>
      )}
    </div>
  )
}
