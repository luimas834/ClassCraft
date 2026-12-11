// The routine grid: days down the side, periods across the top.
//
// It receives one RoutineView and draws one page of it. Every position comes
// from layout.js, so this file only decides what things look like, never
// where they go.

import Card from './Card.jsx'
import Cell from './Cell.jsx'
import { COLUMN_START, COLUMNS_OF, LANE_ROWS_CLASS } from './gridClasses.js'
import { buildColumns, clashingCardIds, layOutWeek } from './layout.js'
import { cn } from '../../lib/cn.js'

export default function RoutineGrid({
  view, viewKind, itemId, week = 'both', compact = false,
  editable = false, options = [], highlightCardId = null, versionId, onToggleLock, onRemove, onShowProblems,
}) {
  const columns = buildColumns(view.periods)
  const days = layOutWeek(view, { view: viewKind, itemId, week })
  const clashing = clashingCardIds(view)
  const columnsClass = COLUMNS_OF[columns.length] ?? COLUMNS_OF[12]

  if (days.length === 0) {
    return null
  }

  return (
    <div className="overflow-x-auto">
      <div className="min-w-[48rem] rounded-control border border-border bg-surface">
        <div className="flex border-b border-border">
          <div className="w-14 shrink-0 border-r border-border px-2 py-1" />
          <div className={cn('flex-1 grid', columnsClass)}>
            {columns.map((column, index) => (
              <div
                key={`${column.kind}-${column.period.id}-${index}`}
                className={cn(
                  'px-1 py-1 text-center text-detail',
                  column.kind === 'break' ? 'bg-page text-muted' : 'text-text',
                )}
              >
                {column.kind === 'break' ? (
                  <span>Break</span>
                ) : (
                  <>
                    <span className="block font-semibold">{column.period.number}</span>
                    <span className="tabular block text-muted">{column.period.start}</span>
                  </>
                )}
              </div>
            ))}
          </div>
        </div>

        {days.map(({ day, cards }) => (
          <div key={day.id} className="flex border-b border-border last:border-b-0">
            <div className="flex w-14 shrink-0 items-center border-r border-border px-2 text-body font-medium">
              {day.short_name}
            </div>
            <div
              className={cn(
                'relative flex-1 grid',
                columnsClass,
                LANE_ROWS_CLASS,
                compact ? 'min-h-[44px]' : 'min-h-[64px]',
              )}
            >
              {/* The empty cells behind the cards. They are placed by hand
                  too, so the browser never has to guess where anything goes. */}
              {columns.map((column, index) => column.kind === 'break' ? (
                <div
                  key={`break-${day.id}-${index}`}
                  className={cn('row-start-1 row-span-12 border-r border-border bg-page', COLUMN_START[index + 1])}
                  aria-hidden="true"
                />
              ) : (
                <Cell
                  key={`cell-${day.id}-${column.period.id}`}
                  dayId={day.id}
                  period={column.period}
                  index={index}
                  option={options.find((slot) => slot.day_id === day.id && slot.period_id === column.period.id)}
                  
                />
              ))}

              {cards.map((placed) => (
                <Card
                  key={placed.card.card_id}
                  view={view}
                  placed={placed}
                  viewKind={viewKind}
                  compact={compact}
                  hasProblem={clashing.has(placed.card.card_id)}
                  editable={editable}
                  optionFor={(dayId, periodId) => options.find((slot) => slot.day_id === dayId && slot.period_id === periodId)}
                  highlighted={placed.card.card_id === highlightCardId}
                  versionId={versionId}
                  onToggleLock={onToggleLock}
                  onRemove={onRemove}
                  onShowProblems={onShowProblems}
                />
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}




