// SCR-22 Routine editor.
//
// One routine opens as a grid with the three views and the week filter.
// Drafts can be edited on desktop; later editor controls build on this page.

import { AlertTriangle, Check, ChevronLeft } from 'lucide-react'
import { useEffect, useState } from 'react'
import { DndContext, KeyboardSensor, PointerSensor, useSensor, useSensors } from '@dnd-kit/core'
import { useQueryClient } from '@tanstack/react-query'
import { Link, useParams, useSearchParams } from 'react-router-dom'

import PublishDialog from './PublishDialog.jsx'
import { cardOptionsQuery, useLockCard, useMoveCard, useRoutine, useUnplaceCard } from '../../api/routines.js'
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
import ClashPopover from '../../components/grid/ClashPopover.jsx'
import ProblemsList from '../../components/grid/ProblemsList.jsx'
import SaveIndicator from '../../components/grid/SaveIndicator.jsx'
import UnplacedPanel from '../../components/grid/UnplacedPanel.jsx'
import { editorActions, getEditorState, useEditorStore } from '../../stores/editorStore.js'
import { notify } from '../../components/ui/Toaster.jsx'
import ScoreBox from './ScoreBox.jsx'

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
  const [exporting, setExporting] = useState(null)
  const [activeCardId, setActiveCardId] = useState(null)
  const [wideEnough, setWideEnough] = useState(false)
  const [flashCardId, setFlashCardId] = useState(null)
  const queryClient = useQueryClient()
  const moveCard = useMoveCard(id)
  const unplaceCard = useUnplaceCard(id)
  const lockCard = useLockCard(id)
  const editor = useEditorStore()
  const sensors = useSensors(
    useSensor(PointerSensor, { activationConstraint: { distance: 5 } }),
    useSensor(KeyboardSensor),
  )

  const viewKind = params.get('view') || 'class'
  const week = params.get('week') || 'both'
  const view = routine.data
  const revision = view?.version?.revision ?? 0
  const isDraftForEditing = view?.version?.status === 'draft'
  const editingEnabled = isDraftForEditing && wideEnough

  useEffect(() => {
    const media = window.matchMedia?.('(min-width: 1024px)')
    if (!media) return undefined
    const update = () => setWideEnough(media.matches)
    update()
    media.addEventListener?.('change', update)
    return () => media.removeEventListener?.('change', update)
  }, [])

  useEffect(() => {
    if (!activeCardId || !isDraftForEditing) return
    let cancelled = false
    queryClient.fetchQuery(cardOptionsQuery(id, activeCardId, revision))
      .then((result) => {
        if (!cancelled) editorActions.setOptions(activeCardId, revision, result.slots)
      })
      .catch((error) => {
        if (!cancelled) {
          notify.problem(error.message || 'Could not check available slots.')
          editorActions.clearDrag()
          setActiveCardId(null)
        }
      })
    return () => { cancelled = true }
  }, [activeCardId, id, revision, isDraftForEditing, queryClient])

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

  function handleDragStart(card) {
    setActiveCardId(card.card_id)
    editorActions.startDrag(card.card_id)
  }

  async function handleDndEnd(event) {
    const card = event.active?.data?.current?.card
    const target = event.over?.data?.current

    if (!card || !target) {
      handleDragEnd()
      return
    }

    if (target.type === 'unplaced') {
      if (card.placement) await handleUnplace(card.card_id)
      handleDragEnd()
      return
    }

    if (target.type === 'slot') {
      handleDrop({
        cardId: card.card_id,
        dayId: target.dayId,
        periodId: target.periodId,
        option: target.option,
      })
      return
    }

    handleDragEnd()
  }

  function handleDragEnd() {
    if (getEditorState().clashDrop) return
    editorActions.clearDrag()
    setActiveCardId(null)
  }

  async function saveMove(drop, force = false) {
    const cardId = drop.cardId
    editorActions.setSaveState('saving')
    try {
      await moveCard.mutateAsync({
        cardId,
        revision,
        dayId: drop.dayId,
        periodId: drop.periodId,
        roomId: viewKind === 'room' ? Number(itemId) : null,
        force,
      })
      editorActions.setSaveState('saved')
      notify.done('Saved')
      editorActions.closeForce()
      editorActions.clearDrag()
      setActiveCardId(null)
    } catch (error) {
      editorActions.setSaveState('idle')
      if (error.code === 'stale_revision') {
        await routine.refetch()
        notify.problem('Somebody else changed this routine. It has been reloaded.')
      } else {
        notify.problem(error.message || 'Could not save this move.')
      }
      editorActions.closeForce()
      editorActions.clearDrag()
      setActiveCardId(null)
    }
  }

  function handleDrop(drop) {
    const option = drop.option
    if (!option || option.state === 'blocked') {
      notify.problem(option?.reasons?.[0]?.text || 'This slot is not available for this card.')
      handleDragEnd()
      return
    }
    if (option.state === 'clash') {
      editorActions.askToForce(drop)
      return
    }
    saveMove(drop, false)
  }

  async function handleUnplace(cardId) {
    try {
      await unplaceCard.mutateAsync({ cardId, revision })
      notify.done('Card removed from routine')
    } catch (error) {
      notify.problem(error.message || 'Could not remove this card.')
    }
  }

  async function handleLock(card) {
    try {
      const locked = !card.placement?.locked
      await lockCard.mutateAsync({ cardId: card.card_id, revision, locked })
      notify.done(locked ? 'Card locked' : 'Card unlocked')
    } catch (error) {
      notify.problem(error.message || 'Could not change the card lock.')
    }
  }

  function showProblemCard(card) {
    const cardId = card.card_id
    let nextView = 'class'
    let nextId = card.audiences?.[0]?.class_id
    if (!nextId && card.teacher_ids?.length) {
      nextView = 'teacher'
      nextId = card.teacher_ids[0]
    }
    if (!nextId && card.placement?.room_id) {
      nextView = 'room'
      nextId = card.placement.room_id
    }
    if (nextId) goTo({ view: nextView, itemId: nextId, week })
    setFlashCardId(cardId)
    window.setTimeout(() => setFlashCardId(null), 1800)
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
  const locked = (view.cards ?? []).filter((card) => card.placement?.locked).length
  const status = STATUS_WORDS[version.status] ?? STATUS_WORDS.draft
  const blocked = whyPublishIsOff(problems, unplaced)
  const isDraft = version.status === 'draft'
  async function exportRoutine(format) {
    setExporting(format)
    try {
      const query = new URLSearchParams({
        version: version.status === 'published' ? 'published' : String(version.id),
        view: viewKind,
        ids: itemId ? String(itemId) : 'all',
        week,
      })
      const response = await fetch(`/api/v1/export/${format}?${query}`, {
        credentials: 'include',
      })
      if (!response.ok) {
        let message = 'Export failed.'
        try {
          const body = await response.json()
          message = body?.error?.message || message
        } catch {
          // Keep the fallback error message if the response is not JSON.
        }
        throw new Error(message)
      }
      const blob = await response.blob()
      const url = URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = `routine-${viewKind}-${itemId || 'all'}.${format === 'xlsx' ? 'xlsx' : 'pdf'}`
      document.body.appendChild(link)
      link.click()
      link.remove()
      URL.revokeObjectURL(url)
      notify.done(`${format.toUpperCase()} exported successfully`)
    } catch (error) {
      notify.problem(error.message || 'Could not export routine.')
    } finally {
      setExporting(null)
    }
  }

  return (
    <DndContext sensors={sensors} onDragStart={(event) => handleDragStart(event.active.data.current.card)} onDragEnd={handleDndEnd} onDragCancel={handleDragEnd}>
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

        <ScoreBox score={version.score} detail={version.score_detail} />

        <Badge tone={problems ? 'danger' : 'success'} icon={problems ? AlertTriangle : Check}>
          {problems ? `${problems} problems` : 'No problems'}
        </Badge>
        <Badge tone={unplaced ? 'warning' : 'neutral'}>{unplaced} unplaced</Badge>
        {isDraft && <SaveIndicator state={editor.saveState} />}

        <div className="ml-auto flex items-center gap-2">
          <Button disabled={Boolean(exporting)} onClick={() => exportRoutine('pdf')}>
            {exporting === 'pdf' ? 'Exporting...' : 'Export PDF'}
          </Button>
          <Button disabled={Boolean(exporting)} onClick={() => exportRoutine('xlsx')}>
            {exporting === 'xlsx' ? 'Exporting...' : 'Export Excel'}
          </Button>
          {isDraft && locked > 0 && (
            <Link to={`/app/generate?from=${version.id}`} className="text-small text-brand-700 hover:underline">
              Generate from this draft
            </Link>
          )}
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
          {isDraft && !wideEnough && (
            <p className="mb-2 rounded-control border border-border bg-page px-3 py-2 text-small text-muted">
              Editing is available on screens 1024 px wide or larger.
            </p>
          )}
          <ProblemsList
            problems={view.problems ?? []}
            onShow={(problem) => {
              const card = view.cards.find((one) => one.card_id === problem.card_ids?.[0])
              if (card) showProblemCard(card)
            }}
          />
          <div className="flex flex-col gap-4 lg:flex-row lg:items-start">
            <div className="min-w-0 flex-1">
              <RoutineGrid
                view={view}
                viewKind={viewKind}
                itemId={itemId}
                week={week}
                editable={editingEnabled}
                options={editor.optionsFor === `${activeCardId}:${revision}` ? editor.options : []}
                onDragStart={handleDragStart}
                onDragEnd={handleDragEnd}
                onDropCard={handleDrop}
                highlightCardId={flashCardId}
                versionId={version.id}
                onToggleLock={handleLock}
                onRemove={(card) => handleUnplace(card.card_id)}
                onShowProblems={showProblemCard}
              />
              <Legend view={view} />
            </div>
            {editingEnabled && (
              <UnplacedPanel
                view={view}
                viewKind={viewKind}
                itemId={itemId}
                editable={editingEnabled}
                onDragStart={handleDragStart}
                onUnplace={handleUnplace}
              />
            )}
          </div>
        </>
      ) : (
        <EmptyState title={placeholderFor(viewKind)}>
          Pick one from the list above to see its routine.
        </EmptyState>
      )}

      {editor.clashDrop && (
        <ClashPopover
          drop={editor.clashDrop}
          busy={moveCard.isPending}
          onCancel={() => {
            editorActions.closeForce()
            handleDragEnd()
          }}
          onPlaceAnyway={() => saveMove(editor.clashDrop, true)}
        />
      )}

      {publishing && (
        <PublishDialog
          routine={{ id: version.id, name: version.name, problems, unplaced }}
          onClose={() => setPublishing(false)}
        />
      )}
    </div>
    </DndContext>
  )
}









