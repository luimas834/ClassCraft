// SCR-22 Routine editor, in its read-only form.
//
// One routine opens as a grid with the three views and the week filter.
// Dragging, locking and the unplaced panel arrive with IT-47 and IT-48; what
// is here is everything a committee member needs in order to look at a
// routine and publish it.

import { AlertTriangle, Check, ChevronLeft } from 'lucide-react'
import { useState } from 'react'
import { Link, useParams, useSearchParams } from 'react-router-dom'

import PublishDialog from './PublishDialog.jsx'
import { useRoutine } from '../../api/routines.js'
import Badge from '../../components/ui/Badge.jsx'
import Button from '../../components/ui/Button.jsx'
import EmptyState from '../../components/ui/EmptyState.jsx'
import ErrorState from '../../components/ui/ErrorState.jsx'
import Legend from '../../components/grid/Legend.jsx'
import RoutineGrid from '../../components/grid/RoutineGrid.jsx'
import { SkeletonRows } from '../../components/ui/Skeleton.jsx'
import Tooltip from '../../components/ui/Tooltip.jsx'
import ViewPicker, { placeholderFor } from '../../components/grid/ViewPicker.jsx'
import WeekToggle from '../../components/grid/WeekToggle.jsx'
import { itemsOf } from '../../components/grid/layout.js'

const STATUS_WORDS = {
  draft: { label: 'Draft', tone: 'neutral' },
  published: { label: 'Published', tone: 'success' },
  archived: { label: 'Archived', tone: 'neutral' },
}

/** "Fix 3 problems and place 2 cards before publishing" */
export function whyPublishIsOff(problems, unplaced) {
  const parts = []
  if (problems) {
    parts.push(`Fix ${problems} problems`)
  }
  if (unplaced) {
    parts.push(`place ${unplaced} cards`)
  }
  return parts.length ? `${parts.join(' and ')} before publishing` : null
}

export default function RoutinePage() {
  const { id } = useParams()
  const routine = useRoutine(id)
  const [params, setParams] = useSearchParams()
  const [publishing, setPublishing] = useState(false)

  const viewKind = params.get('view') || 'class'
  const week = params.get('week') || 'both'
  const view = routine.data

  // The chosen item lives in the address, so a link to one class's page can
  // be shared and a reload keeps the page the member was looking at.
  const items = itemsOf(view, viewKind)
  const itemId = params.get('id') || (items.length === 1 ? String(items[0].id) : null)

  function goTo(next) {
    const updated = new URLSearchParams(params)
    updated.set('view', next.view ?? viewKind)
    if (next.itemId) {
      updated.set('id', String(next.itemId))
    } else {
      updated.delete('id')
    }
    if (next.week) {
      updated.set('week', next.week)
    }
    setParams(updated, { replace: true })
  }

  if (routine.isPending) {
    return <SkeletonRows rows={6} columns={6} />
  }

  if (routine.isError) {
    return <ErrorState message="Could not load the routine." onRetry={routine.refetch} />
  }

  const version = view.version
  const problems = (view.problems ?? []).length
  const unplaced = (view.cards ?? []).filter((card) => !card.placement).length
  const status = STATUS_WORDS[version.status] ?? STATUS_WORDS.draft
  const blocked = whyPublishIsOff(problems, unplaced)
  const isDraft = version.status === 'draft'

  return (
    <div>
      <div className="mb-3 flex flex-wrap items-center gap-3">
        <Link
          to="/app/routines"
          className="inline-flex items-center gap-1 text-body text-brand-700 hover:underline"
        >
          <ChevronLeft size={16} aria-hidden="true" />
          Routines
        </Link>

        <h1 className="text-title font-semibold text-text">{version.name}</h1>
        <Badge tone={status.tone}>{status.label}</Badge>

        {version.score !== null && version.score !== undefined && (
          <Badge tone="info">Score {version.score}</Badge>
        )}

        <Badge tone={problems ? 'danger' : 'success'} icon={problems ? AlertTriangle : Check}>
          {problems ? `${problems} problems` : 'No problems'}
        </Badge>
        <Badge tone={unplaced ? 'warning' : 'neutral'}>{unplaced} unplaced</Badge>

        <div className="ml-auto">
          {isDraft ? (
            <Tooltip text={blocked}>
              <Button variant="primary" disabled={Boolean(blocked)} onClick={() => setPublishing(true)}>
                Publish…
              </Button>
            </Tooltip>
          ) : null}
        </div>
      </div>

      {!isDraft && (
        <p className="mb-3 rounded-control border border-border bg-page px-3 py-2 text-body text-muted">
          This routine is {version.status} and cannot be changed.
        </p>
      )}

      <div className="mb-2 flex flex-wrap items-center gap-3">
        <ViewPicker view={view} viewKind={viewKind} itemId={itemId} onChange={goTo} />
        <WeekToggle view={view} week={week} onChange={(next) => goTo({ week: next, itemId })} />
      </div>

      {itemId ? (
        <>
          <RoutineGrid view={view} viewKind={viewKind} itemId={itemId} week={week} />
          <Legend view={view} />
        </>
      ) : (
        <EmptyState title={placeholderFor(viewKind)}>
          Pick one from the list above to see its routine.
        </EmptyState>
      )}

      {publishing && (
        <PublishDialog
          routine={{ id: version.id, name: version.name, problems, unplaced }}
          onClose={() => setPublishing(false)}
        />
      )}
    </div>
  )
}
