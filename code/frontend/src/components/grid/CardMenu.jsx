
import { Link } from 'react-router-dom'

export default function CardMenu({
  card,
  versionId,
  onLock,
  onRemove,
  onShowProblems,
  onClose,
}) {
  const locked = Boolean(card.placement?.locked)

  return (
    <div className="absolute right-0 top-full z-40 mt-1 w-56 rounded-control border border-border bg-surface p-1 shadow-lg">
      <button
        className="block w-full rounded px-3 py-2 text-left text-small hover:bg-page"
        onClick={onLock}
      >
        {locked ? 'Unlock' : 'Lock'}
      </button>

      <button
        className="block w-full rounded px-3 py-2 text-left text-small hover:bg-page"
        onClick={onRemove}
      >
        Remove from routine
      </button>

      {card.teacher_ids?.[0] && (
        <Link
          className="block rounded px-3 py-2 text-small hover:bg-page"
          to={`/app/routines/${versionId}?view=teacher&id=${card.teacher_ids[0]}`}
          onClick={onClose}
        >
          Show teacher&apos;s routine
        </Link>
      )}

      {card.placement?.room_id && (
        <Link
          className="block rounded px-3 py-2 text-small hover:bg-page"
          to={`/app/routines/${versionId}?view=room&id=${card.placement.room_id}`}
          onClick={onClose}
        >
          Show room&apos;s routine
        </Link>
      )}

      {card.lesson_id && (
        <Link
          className="block rounded px-3 py-2 text-small hover:bg-page"
          to={`/app/data/lessons?lesson=${card.lesson_id}`}
          onClick={onClose}
        >
          Open lesson
        </Link>
      )}

      {onShowProblems && (
        <button
          className="block w-full rounded px-3 py-2 text-left text-small hover:bg-page"
          onClick={onShowProblems}
        >
          Show problems
        </button>
      )}
    </div>
  )
}
