// One lesson card on the grid.
//
// It carries the course colour, the two lines of Part 7.4 and the icons that
// say what is special about it. Part 7.1 forbids colour as the only signal,
// so a clash is red *and* carries a warning triangle, and a locked card has a
// lock as well as its outline.

import { AlertTriangle, FlaskConical, HelpCircle, Lock, Pin } from 'lucide-react'
import { useState } from 'react'

import CardDetails from './CardDetails.jsx'
import { COLUMN_SPAN, COLUMN_START, COURSE_CLASSES, ROW_SPAN, ROW_START } from './gridClasses.js'
import { cardLines } from './layout.js'
import { cn } from '../../lib/cn.js'
import { courseColour } from '../../lib/colours.js'

export default function Card({ view, placed, viewKind, hasProblem, compact = false }) {
  const [open, setOpen] = useState(false)
  const { card } = placed
  const [first, second] = cardLines(view, card, viewKind)

  const colour = COURSE_CLASSES[courseColour(card.course)]
  const locked = Boolean(card.placement?.locked)

  return (
    <div
      className={cn(
        'relative min-w-0 p-0.5',
        COLUMN_START[placed.columnStart],
        COLUMN_SPAN[placed.columnSpan],
        ROW_START[placed.rowStart],
        ROW_SPAN[placed.rowSpan],
      )}
    >
      <div
        tabIndex={0}
        role="group"
        aria-label={`${first}${second ? `, ${second}` : ''}`}
        onMouseEnter={() => setOpen(true)}
        onMouseLeave={() => setOpen(false)}
        onFocus={() => setOpen(true)}
        onBlur={() => setOpen(false)}
        className={cn(
          'flex h-full flex-col justify-center overflow-hidden rounded-control border-l-4 px-1.5 py-0.5',
          'text-detail leading-tight text-text focus:outline-none focus:ring-focus focus:ring-brand-600',
          colour,
          hasProblem && 'ring-1 ring-danger',
        )}
      >
        <p className="flex min-w-0 items-center gap-1 font-semibold">
          <span className="truncate">{first}</span>
          <span className="ml-auto flex shrink-0 items-center gap-0.5">
            {hasProblem && (
              <AlertTriangle size={14} className="text-danger" aria-label="This card clashes" />
            )}
            {locked && <Lock size={14} aria-label="Locked" />}
            {card.fixed && <Pin size={14} aria-label="Fixed slot" />}
            {card.course.kind === 'lab' && <FlaskConical size={14} aria-label="Lab" />}
            {card.needs_confirmation && (
              <HelpCircle size={14} aria-label="Needs confirmation" />
            )}
            {card.weeks !== 'all' && (
              <span className="rounded-sm bg-surface px-1 font-semibold">{card.weeks}</span>
            )}
          </span>
        </p>
        {!compact && second && <p className="truncate text-muted">{second}</p>}
      </div>

      {open && <CardDetails view={view} card={card} />}

      {placed.hiddenCount > 0 && (
        <p className="text-detail text-muted">+{placed.hiddenCount} more</p>
      )}
    </div>
  )
}
