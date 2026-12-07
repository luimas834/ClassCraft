// The box that opens when the pointer rests on a card, or it is focused.
//
// It says in full what the card only abbreviates: the course title, the
// teachers' real names, every class and group, the room and the time.

import { cardLines, timeOf } from './layout.js'

function namesOf(list, ids) {
  return (ids ?? [])
    .map((id) => (list ?? []).find((one) => one.id === id))
    .filter(Boolean)
    .map((one) => one.name)
}

export default function CardDetails({ view, card }) {
  const teachers = namesOf(view.teachers, card.teacher_ids)

  const audiences = (card.audiences ?? []).map((audience) => {
    const klass = (view.classes ?? []).find((one) => one.id === audience.class_id)
    const group = (klass?.divisions ?? [])
      .flatMap((division) => division.groups ?? [])
      .find((one) => one.id === audience.group_id)
    return group ? `${klass?.code ?? ''} ${group.name}` : (klass?.code ?? '')
  })

  const room = card.placement
    ? (view.rooms ?? []).find((one) => one.id === card.placement.room_id)
    : null

  const weeks =
    card.weeks === 'all'
      ? 'Every week'
      : card.weeks === 'A'
        ? view.labels?.week_a || 'Week A'
        : view.labels?.week_b || 'Week B'

  return (
    <div
      role="tooltip"
      className="pointer-events-none absolute left-0 top-full z-40 mt-1 w-64 rounded-control
                 border border-border bg-surface p-2 text-detail text-text shadow-lg"
    >
      <p className="font-semibold">{card.course.code}</p>
      {card.course.title && <p className="text-muted">{card.course.title}</p>}
      <dl className="mt-1 space-y-0.5">
        <Line label="Teachers" value={teachers.join(', ') || '—'} />
        <Line label="Classes" value={audiences.join(', ') || '—'} />
        <Line label="Room" value={room ? room.name : '—'} />
        <Line label="Weeks" value={weeks} />
        <Line label="Time" value={timeOf(view, card) || '—'} />
      </dl>
      {card.needs_confirmation && (
        <p className="mt-1 text-warning">This lesson still needs confirmation.</p>
      )}
    </div>
  )
}

function Line({ label, value }) {
  return (
    <div className="flex gap-2">
      <dt className="w-16 shrink-0 text-muted">{label}</dt>
      <dd className="min-w-0 flex-1">{value}</dd>
    </div>
  )
}

/** Exported for the card, which shows the same two lines in its own small space. */
export { cardLines }
