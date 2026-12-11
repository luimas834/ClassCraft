import { Search } from 'lucide-react'
import { useMemo, useState } from 'react'
import { useDraggable, useDroppable } from '@dnd-kit/core'
import { cn } from '../../lib/cn.js'

function UnplacedCard({ card, editable }) {
  const { attributes, listeners, setNodeRef, isDragging } = useDraggable({
    id: `card-${card.card_id}`,
    disabled: !editable,
    data: { type: 'card', card },
  })

  return (
    <li
      ref={setNodeRef}
      {...attributes}
      {...listeners}
      className={cn(
        'cursor-grab rounded-control border border-border bg-page px-2 py-2 text-small active:cursor-grabbing',
        isDragging && 'opacity-30',
      )}
    >
      <p className="font-semibold">{card.course?.code ?? 'Lesson'}</p>
      <p className="text-muted">{card.course?.title ?? ''}</p>
    </li>
  )
}

export default function UnplacedPanel({ view, viewKind, itemId, editable = false }) {
  const [search, setSearch] = useState('')
  const [onlyThis, setOnlyThis] = useState(false)

  const { setNodeRef, isOver } = useDroppable({
    id: 'unplaced-panel',
    data: { type: 'unplaced' },
    disabled: !editable,
  })

  const unplaced = useMemo(() => {
    const query = search.trim().toLowerCase()
    return (view.cards ?? []).filter((card) => {
      if (card.placement) return false
      if (onlyThis) {
        if (viewKind === 'class' && !(card.audiences ?? []).some((one) => String(one.class_id) === String(itemId))) return false
        if (viewKind === 'teacher' && !(card.teacher_ids ?? []).some((one) => String(one) === String(itemId))) return false
        if (viewKind === 'room') return false
      }
      const label = `${card.course?.code ?? ''} ${card.course?.title ?? ''}`.toLowerCase()
      return !query || label.includes(query)
    })
  }, [view.cards, search, onlyThis, viewKind, itemId])

  return (
    <aside
      ref={setNodeRef}
      className={cn(
        'mt-4 w-full rounded-control border border-border bg-surface p-3 lg:mt-0 lg:w-64 lg:shrink-0',
        isOver && 'border-brand-600 bg-brand-50/30',
      )}
      aria-label="Unplaced cards"
    >
      <h2 className="mb-2 text-body font-semibold">Unplaced cards ({unplaced.length})</h2>
      <label className="mb-2 flex h-control items-center gap-2 rounded-control border border-border px-2">
        <Search size={15} className="text-muted" />
        <input
          value={search}
          onChange={(event) => setSearch(event.target.value)}
          placeholder="Search cards"
          className="min-w-0 flex-1 bg-transparent text-small outline-none"
        />
      </label>
      <label className="mb-3 flex items-center gap-2 text-small text-muted">
        <input type="checkbox" checked={onlyThis} onChange={(event) => setOnlyThis(event.target.checked)} />
        Only this class/teacher/room
      </label>
      {unplaced.length === 0 ? (
        <p className="py-4 text-center text-small text-muted">No unplaced cards.</p>
      ) : (
        <ul className="space-y-2">
          {unplaced.map((card) => (
            <UnplacedCard key={card.card_id} card={card} editable={editable} />
          ))}
        </ul>
      )}
    </aside>
  )
}


