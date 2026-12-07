// SCR-10 Dashboard: where the work stands, and what to do next.
//
// This is the heart of the "one obvious next step" rule. A new committee
// member can follow the checklist from top to bottom without being told how
// the application works.

import { Upload } from 'lucide-react'
import { useNavigate } from 'react-router-dom'

import ActivityCard from './ActivityCard.jsx'
import Checklist from './Checklist.jsx'
import DraftCard from './DraftCard.jsx'
import PublishedCard from './PublishedCard.jsx'
import { useDashboard } from '../../api/dashboard.js'
import Button from '../../components/ui/Button.jsx'
import EmptyState from '../../components/ui/EmptyState.jsx'
import ErrorState from '../../components/ui/ErrorState.jsx'
import PageHeader from '../../components/ui/PageHeader.jsx'
import { SkeletonRows } from '../../components/ui/Skeleton.jsx'

export const WELCOME = 'Welcome to ClassCraft. Start by bringing in your data.'

/** True when the department has entered nothing at all yet. */
export function isEmpty(counts) {
  return Object.values(counts ?? {}).every((count) => count === 0)
}

export default function DashboardPage() {
  const dashboard = useDashboard()
  const navigate = useNavigate()

  if (dashboard.isPending) {
    return <SkeletonRows rows={6} columns={2} />
  }

  if (dashboard.isError) {
    return <ErrorState message="Could not load the dashboard." onRetry={dashboard.refetch} />
  }

  const data = dashboard.data

  if (isEmpty(data.counts)) {
    return (
      <div>
        <PageHeader title="Dashboard" />
        <EmptyState
          icon={Upload}
          title={WELCOME}
          actions={
            <>
              <Button variant="primary" onClick={() => navigate('/app/import')}>
                Import data
              </Button>
              <Button onClick={() => navigate('/app/data/teachers')}>Enter data by hand</Button>
            </>
          }
        />
      </div>
    )
  }

  return (
    <div>
      <PageHeader title="Dashboard" />

      <div className="grid gap-4 lg:grid-cols-3">
        <div className="lg:col-span-2">
          <Checklist dashboard={data} />
        </div>

        <div className="flex flex-col gap-4">
          <PublishedCard published={data.published} />
          <DraftCard draft={data.latest_draft} />
          <ActivityCard rows={data.recent_activity} />
        </div>
      </div>
    </div>
  )
}
