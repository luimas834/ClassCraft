import { useDroppable } from '@dnd-kit/core'
import { cn } from '../../lib/cn.js'
import { COLUMN_START } from './gridClasses.js'

export default function Cell({ dayId, period, index, option }) {
  const state = option?.state
  const style = state === 'free'
    ? 'border-2 border-dashed border-success bg-success/10'
    : state === 'clash'
      ? 'border-2 border-solid border-danger bg-danger/10'
      : state === 'blocked'
        ? 'border border-border bg-[repeating-linear-gradient(135deg,transparent,transparent_5px,rgba(100,100,100,.12)_5px,rgba(100,100,100,.12)_10px)]'
        : ''

  const { setNodeRef, isOver } = useDroppable({
    id: `slot-${dayId}-${period.id}`,
    data: { type: 'slot', dayId, periodId: period.id, option },
    disabled: !option,
  })

  return (
    <div
      ref={setNodeRef}
      className={cn(
        'row-start-1 row-span-12 min-h-full border-r border-border last:border-r-0',
        COLUMN_START[index + 1],
        option && style,
        option && 'relative z-0',
        isOver && state === 'free' && 'ring-2 ring-inset ring-success',
        isOver && state === 'clash' && 'ring-2 ring-inset ring-danger',
      )}
      title={option?.reasons?.map((reason) => reason.text).join('\n') || undefined}
      aria-label={option ? `${period.number}: ${state}` : undefined}
    >
      {state === 'clash' && option.reasons?.length > 0 && (
        <span className="absolute right-1 top-1 rounded bg-danger px-1 text-[10px] font-semibold text-white">
          {option.reasons.length}
        </span>
      )}
      {isOver && state === 'clash' && (
        <div className="absolute left-full top-0 z-30 ml-1 w-64 rounded-control border border-danger bg-surface p-2 text-small text-text shadow-lg">
          {option.reasons.slice(0, 2).map((reason, reasonIndex) => (
            <p key={`${reason.rule}-${reasonIndex}`}>{reason.text}</p>
          ))}
        </div>
      )}
    </div>
  )
}

