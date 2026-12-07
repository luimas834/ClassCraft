// SCR-23 Routines: every version there has ever been.
//
// Each generation, copy, repair or import is a version in this list, and
// exactly one of them is published. Everything that can be done to a routine
// starts here.

import { CalendarDays } from 'lucide-react'
import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'

import PublishDialog from './PublishDialog.jsx'
import RenameDialog from './RenameDialog.jsx'
import {
  useCreateRoutine,
  useDeleteRoutine,
  useRoutines,
} from '../../api/routines.js'
import Badge from '../../components/ui/Badge.jsx'
import Button from '../../components/ui/Button.jsx'
import ConfirmDialog from '../../components/ui/ConfirmDialog.jsx'
import EmptyState from '../../components/ui/EmptyState.jsx'
import ErrorState from '../../components/ui/ErrorState.jsx'
import PageHeader from '../../components/ui/PageHeader.jsx'
import { SkeletonRows } from '../../components/ui/Skeleton.jsx'
import Table from '../../components/ui/Table.jsx'
import Tooltip from '../../components/ui/Tooltip.jsx'
import { shortDate } from '../../lib/dates.js'
import { notify } from '../../components/ui/Toaster.jsx'

const STATUS_WORDS = {
  draft: { label: 'Draft', tone: 'neutral' },
  published: { label: 'Published', tone: 'success' },
  archived: { label: 'Archived', tone: 'neutral' },
}

export const COMPARE_TOOLTIP = 'Tick two routines to compare'
export const DELETE_TOOLTIP = 'The published routine cannot be deleted'

/** "Repair of v3 · M. Tasnim", the "Made by" column of SCR-23. */
export function madeBy(routine, all) {
  const parent = (all ?? []).find((one) => one.id === routine.parent_id)
  const of = parent ? ` of v${parent.number}` : ''

  const source =
    routine.source === 'generated'
      ? 'Generated'
      : routine.source === 'manual'
        ? 'Edited by hand'
        : routine.source === 'repair'
          ? `Repair${of}`
          : routine.source === 'copy'
            ? `Copy${of}`
            : 'Imported'

  return routine.created_by_name ? `${source} · ${routine.created_by_name}` : source
}

/** The published routine first, then the rest as the server ordered them. */
export function publishedFirst(routines) {
  const published = (routines ?? []).filter((one) => one.status === 'published')
  const others = (routines ?? []).filter((one) => one.status !== 'published')
  return [...published, ...others]
}

export default function RoutinesPage() {
  const routines = useRoutines()
  const create = useCreateRoutine()
  const remove = useDeleteRoutine()
  const navigate = useNavigate()

  const [ticked, setTicked] = useState([])
  const [renaming, setRenaming] = useState(null)
  const [publishing, setPublishing] = useState(null)
  const [deleting, setDeleting] = useState(null)

  function tick(id) {
    setTicked((before) =>
      before.includes(id) ? before.filter((one) => one !== id) : [...before, id],
    )
  }

  async function makeEmptyDraft() {
    const made = await create.mutateAsync({ name: 'New draft' })
    navigate(`/app/routines/${made.id}`)
  }

  async function copy(routine) {
    const made = await create.mutateAsync({ name: `Copy of ${routine.name}`, copyOf: routine.id })
    navigate(`/app/routines/${made.id}`)
  }

  async function reallyDelete() {
    await remove.mutateAsync({ id: deleting.id })
    setDeleting(null)
    notify.done('Routine deleted')
  }

  if (routines.isPending) {
    return <SkeletonRows rows={5} columns={7} />
  }

  if (routines.isError) {
    return <ErrorState message="Could not load the routines." onRetry={routines.refetch} />
  }

  const rows = publishedFirst(routines.data)

  const columns = [
    {
      key: 'ticked',
      title: '',
      className: 'w-10',
      render: (row) => (
        // A bare box: a table cell has no room for a label beside it, so the
        // name goes to screen readers only.
        <input
          type="checkbox"
          aria-label={`Choose ${row.name}`}
          checked={ticked.includes(row.id)}
          onChange={() => tick(row.id)}
          className="h-4 w-4 rounded border-border text-brand-600"
        />
      ),
    },
    {
      key: 'name',
      title: 'Name',
      render: (row) => (
        <Link to={`/app/routines/${row.id}`} className="text-brand-700 hover:underline">
          {row.name}
        </Link>
      ),
    },
    {
      key: 'status',
      title: 'Status',
      render: (row) => {
        const word = STATUS_WORDS[row.status] ?? STATUS_WORDS.draft
        return <Badge tone={word.tone}>{word.label}</Badge>
      },
    },
    { key: 'made_by', title: 'Made by', render: (row) => madeBy(row, routines.data) },
    {
      key: 'created_at',
      title: 'Created',
      render: (row) => shortDate(row.created_at) ?? '—',
    },
    { key: 'score', title: 'Score', render: (row) => row.score ?? '—' },
    {
      key: 'problems',
      title: 'Problems',
      render: (row) => (row.problems ? <Badge tone="danger">{row.problems}</Badge> : '0'),
    },
    {
      key: 'actions',
      title: 'Actions',
      render: (row) => <RowActions row={row} onRename={setRenaming} onCopy={copy} onPublish={setPublishing} onDelete={setDeleting} />,
    },
  ]

  return (
    <div>
      <PageHeader title="Routines" count={rows.length}>
        <Tooltip text={ticked.length === 2 ? null : COMPARE_TOOLTIP}>
          {/* Comparing two versions arrives with IT-58; the button is here so
              the screen does not change shape when it does. */}
          <Button disabled={ticked.length !== 2}>Compare selected</Button>
        </Tooltip>
        <Button onClick={makeEmptyDraft} loading={create.isPending}>
          New empty draft
        </Button>
        <Button variant="primary" onClick={() => navigate('/app/generate')}>
          Generate
        </Button>
      </PageHeader>

      {rows.length === 0 ? (
        <EmptyState
          icon={CalendarDays}
          title="No routines yet. Generate your first one."
          actions={
            <Button variant="primary" onClick={() => navigate('/app/generate')}>
              Generate
            </Button>
          }
        />
      ) : (
        <div className="rounded-control border border-border bg-surface">
          <Table columns={columns} rows={rows} caption="All routine versions" />
        </div>
      )}

      {renaming && <RenameDialog routine={renaming} onClose={() => setRenaming(null)} />}

      {publishing && (
        <PublishDialog routine={publishing} onClose={() => setPublishing(null)} />
      )}

      {deleting && (
        <ConfirmDialog
          open
          onClose={() => setDeleting(null)}
          onConfirm={reallyDelete}
          title={`Delete ${deleting.name}?`}
          body="This cannot be undone."
          confirmLabel="Delete routine"
          confirmLoading={remove.isPending}
        />
      )}
    </div>
  )
}

function RowActions({ row, onRename, onCopy, onPublish, onDelete }) {
  const isDraft = row.status === 'draft'
  const canPublish = isDraft && !row.problems && !row.unplaced
  const isPublished = row.status === 'published'

  return (
    <div className="flex flex-wrap items-center gap-1">
      <Button variant="ghost" onClick={() => onCopy(row)}>
        Copy
      </Button>
      {isDraft && (
        <Button variant="ghost" onClick={() => onRename(row)}>
          Rename
        </Button>
      )}
      {isDraft && (
        <Tooltip
          text={canPublish ? null : 'Fix the problems and place every card before publishing'}
        >
          <Button variant="ghost" disabled={!canPublish} onClick={() => onPublish(row)}>
            Publish…
          </Button>
        </Tooltip>
      )}
      <Tooltip text={isPublished ? DELETE_TOOLTIP : null}>
        <Button variant="ghost" disabled={isPublished} onClick={() => onDelete(row)}>
          Delete
        </Button>
      </Tooltip>
    </div>
  )
}
