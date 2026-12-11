import { AlertTriangle, FlaskConical, HelpCircle, Lock, MoreVertical, Pin } from 'lucide-react'
import { useState } from 'react'
import { useDraggable, useDroppable } from '@dnd-kit/core'

import CardDetails from './CardDetails.jsx'
import CardMenu from './CardMenu.jsx'
import { COLUMN_SPAN, COLUMN_START, COURSE_CLASSES, ROW_SPAN, ROW_START } from './gridClasses.js'
import { cardLines } from './layout.js'
import { cn } from '../../lib/cn.js'
import { courseColour } from '../../lib/colours.js'

export default function Card({
  view, placed, viewKind, hasProblem, compact = false, editable = false,
  optionFor, highlighted = false,
  versionId, onToggleLock, onRemove, onShowProblems,
}) {
  const [open, setOpen] = useState(false)
  const [menuOpen, setMenuOpen] = useState(false)
  const { card } = placed
  const [first, second] = cardLines(view, card, viewKind)
  const colour = COURSE_CLASSES[courseColour(card.course)]
  const locked = Boolean(card.placement?.locked)
  const canDrag = editable && !locked && !card.fixed
  const dragReason = card.fixed ? 'Fixed slot — set in the lesson' : locked ? 'Locked — press L to unlock' : null

  const {
    attributes,
    listeners,
    setNodeRef: setDraggableRef,
    isDragging,
  } = useDraggable({
    id: `card-${card.card_id}`,
    disabled: !canDrag,
    data: { type: 'card', card },
  })

  const { setNodeRef: setDroppableRef, isOver } = useDroppable({
    id: `card-slot-${card.card_id}`,
    disabled: !editable,
    data: {
      type: 'slot',
      dayId: card.placement?.day_id,
      periodId: card.placement?.period_id,
      option: optionFor?.(card.placement?.day_id, card.placement?.period_id),
    },
  })

  return (
    <div
      ref={(node) => {
        setDraggableRef(node)
        setDroppableRef(node)
      }}
      className={cn(
        'relative min-w-0 p-0.5',
        COLUMN_START[placed.columnStart],
        COLUMN_SPAN[placed.columnSpan],
        ROW_START[placed.rowStart],
        ROW_SPAN[placed.rowSpan],
      )}
    >
      <div
        {...attributes}
        {...listeners}
        tabIndex={canDrag ? 0 : 0}
        role="group"
        data-card-id={card.card_id}
        onContextMenu={(event) => {
          if (!editable) return
          event.preventDefault()
          setMenuOpen(true)
        }}
        onKeyDown={(event) => {
          if (!editable || event.target.closest('button, a, input')) return
          if (event.shiftKey && event.key === 'F10') {
            event.preventDefault()
            setMenuOpen(true)
          } else if (event.key.toLowerCase() === 'l') {
            event.preventDefault()
            onToggleLock?.(card)
          } else if (event.key === 'Delete' || event.key === 'Backspace') {
            event.preventDefault()
            onRemove?.(card)
          }
        }}
        title={dragReason ?? undefined}
        aria-label={`${first}${second ? `, ${second}` : ''}`}
        onMouseEnter={() => setOpen(true)}
        onMouseLeave={() => setOpen(false)}
        onFocus={() => setOpen(true)}
        onBlur={() => setOpen(false)}
        className={cn(
          'relative z-10 flex h-full flex-col justify-center overflow-hidden rounded-control border-l-4 px-1.5 py-0.5',
          canDrag && 'cursor-grab active:cursor-grabbing',
          editable && !canDrag && 'cursor-not-allowed',
          'text-detail leading-tight text-text focus:outline-none focus:ring-focus focus:ring-brand-600',
          colour,
          hasProblem && 'ring-1 ring-danger',
          highlighted && 'animate-pulse ring-2 ring-warning',
          isDragging && 'opacity-30',
          isOver && 'ring-2 ring-brand-600',
        )}
      >
        <p className="flex min-w-0 items-center gap-1 font-semibold">
          <span className="truncate">{first}</span>
          <span className="ml-auto flex shrink-0 items-center gap-0.5">
            {editable && (
              <button
                type="button"
                aria-label="Card menu"
                title="Card menu"
                onClick={(event) => {
                  event.stopPropagation()
                  setMenuOpen((value) => !value)
                }}
                className="rounded p-0.5 hover:bg-surface/70"
              >
                <MoreVertical size={13} />
              </button>
            )}
            {hasProblem && <AlertTriangle size={14} className="text-danger" aria-label="This card clashes" />}
            {locked && <Lock size={14} aria-label="Locked" />}
            {card.fixed && <Pin size={14} aria-label="Fixed slot" />}
            {card.course.kind === 'lab' && <FlaskConical size={14} aria-label="Lab" />}
            {card.needs_confirmation && <HelpCircle size={14} aria-label="Needs confirmation" />}
            {card.weeks !== 'all' && <span className="rounded-sm bg-surface px-1 font-semibold">{card.weeks}</span>}
          </span>
        </p>
        {!compact && second && <p className="truncate text-muted">{second}</p>}
      </div>

      {open && <CardDetails view={view} card={card} />}
      {menuOpen && editable && (
        <CardMenu
          card={card}
          versionId={versionId}
          onLock={() => {
            onToggleLock?.(card)
            setMenuOpen(false)
          }}
          onRemove={() => {
            onRemove?.(card)
            setMenuOpen(false)
          }}
          onShowProblems={() => {
            onShowProblems?.(card)
            setMenuOpen(false)
          }}
          onClose={() => setMenuOpen(false)}
        />
      )}

      {placed.hiddenCount > 0 && <p className="text-detail text-muted">+{placed.hiddenCount} more</p>}
    </div>
  )
}


