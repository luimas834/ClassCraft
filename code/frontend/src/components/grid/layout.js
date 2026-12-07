// Where every card sits on the routine grid.
//
// Only plain functions live here: no React, no requests. The awkward parts of
// Part 7.4 — a two-period card spanning two columns, two groups of a division
// sharing a cell, a week A card sitting above its week B partner — are all
// decided here, so they can be tested without a browser. The same rules serve
// the read-only grid, the editor and the public page.

// Part 7.4: more than four cards in one cell cannot be read, so three are
// drawn and the rest become a "+n more" link.
export const MOST_CARDS_IN_A_CELL = 4
export const SHOWN_WHEN_CROWDED = 3

// A day is drawn as a grid twelve rows deep. Twelve divides by one, two,
// three and four, so a cell split between any allowed number of cards falls
// on whole rows. Without this, a cell split in three next to a cell split in
// two could not line up.
export const LANE_ROWS = 12

export const VIEWS = ['class', 'teacher', 'room']

/** Does this card belong on the page of this class, teacher or room? */
export function belongsTo(card, view, itemId) {
  const wanted = String(itemId)

  if (view === 'teacher') {
    return (card.teacher_ids ?? []).some((id) => String(id) === wanted)
  }
  if (view === 'room') {
    // A card without a slot has no room yet, so it is on nobody's room page.
    return Boolean(card.placement) && String(card.placement.room_id) === wanted
  }
  return (card.audiences ?? []).some((audience) => String(audience.class_id) === wanted)
}

/** Does this card run in the week the filter asks for? */
export function runsInWeek(card, week) {
  if (week === 'both') {
    return true
  }
  return card.weeks === 'all' || card.weeks === week
}

/** True when any card of the routine runs in one week only.
 *
 * The week switch is hidden when this is false, because every card would
 * look the same in all three positions.
 */
export function hasAlternateWeeks(cards) {
  return (cards ?? []).some((card) => card.weeks === 'A' || card.weeks === 'B')
}

/** The columns of the grid: one per period, plus a narrow one for each break.
 *
 * The break column is what the lunch gap is drawn as. It carries no card,
 * because rule H2 forbids a lesson from running across a break.
 */
export function buildColumns(periods) {
  const columns = []
  ;(periods ?? []).forEach((period) => {
    columns.push({ kind: 'period', period })
    if (period.break_after) {
      columns.push({ kind: 'break', period })
    }
  })
  return columns
}

/** The periods a card covers: its own, and the ones after it. */
export function coveredPeriods(card, periods) {
  const start = periods.findIndex((period) => period.id === card.placement.period_id)
  if (start < 0) {
    return []
  }
  return periods.slice(start, start + (card.length ?? 1)).map((period) => period.id)
}

// Week A is drawn above week B, so an alternate pair always reads the same
// way round. A card that runs every week sits between them.
const WEEK_ORDER = { A: 0, all: 1, B: 2 }

function stackOrder(card) {
  return [WEEK_ORDER[card.weeks] ?? 1, card.course?.code ?? '', card.card_id]
}

function comesFirst(one, two) {
  const left = stackOrder(one)
  const right = stackOrder(two)
  for (let index = 0; index < left.length; index += 1) {
    if (left[index] < right[index]) return -1
    if (left[index] > right[index]) return 1
  }
  return 0
}

/** Group the cards of one day into sets that fight over the same cells.
 *
 * Two cards are in the same set when they cover a period in common, directly
 * or through a third card. Each set then shares the height of its cells.
 */
function overlappingSets(placed, periods) {
  const withPeriods = placed.map((card) => ({
    card,
    covers: new Set(coveredPeriods(card, periods)),
  }))

  const sets = []
  withPeriods.forEach((item) => {
    const touching = sets.filter((set) =>
      set.some((other) => [...item.covers].some((period) => other.covers.has(period))),
    )

    if (touching.length === 0) {
      sets.push([item])
      return
    }

    // The new card may join two sets that did not touch before, so they are
    // merged into one.
    const merged = [item, ...touching.flat()]
    touching.forEach((set) => sets.splice(sets.indexOf(set), 1))
    sets.push(merged)
  })

  return sets
}

/** Lay out one day: every card with its column, its span and its share. */
export function layOutDay(cards, day, periods, week) {
  const columns = buildColumns(periods)
  const placed = (cards ?? []).filter(
    (card) => card.placement && card.placement.day_id === day.id && runsInWeek(card, week),
  )

  const laidOut = []

  overlappingSets(placed, periods).forEach((set) => {
    const inOrder = set.map((item) => item.card).sort(comesFirst)
    const crowded = inOrder.length > MOST_CARDS_IN_A_CELL
    const shown = crowded ? inOrder.slice(0, SHOWN_WHEN_CROWDED) : inOrder
    const hidden = inOrder.length - shown.length

    shown.forEach((card, lane) => {
      const columnStart = columns.findIndex(
        (column) => column.kind === 'period' && column.period.id === card.placement.period_id,
      )
      if (columnStart < 0) {
        return
      }

      const rowSpan = LANE_ROWS / shown.length

      laidOut.push({
        card,
        // CSS grid counts its lines from one, not from zero.
        columnStart: columnStart + 1,
        columnSpan: card.length ?? 1,
        rowStart: lane * rowSpan + 1,
        rowSpan,
        lane,
        lanes: shown.length,
        share: 1 / shown.length,
        // Only the last card of a crowded cell carries the link, so the
        // "+2 more" text is drawn once.
        hiddenCount: lane === shown.length - 1 ? hidden : 0,
      })
    })
  })

  return laidOut
}

/** The whole week: one entry per active day, each with its laid-out cards. */
export function layOutWeek(view, { view: kind = 'class', itemId, week = 'both' } = {}) {
  if (!view || !itemId) {
    return []
  }

  const periods = view.periods ?? []
  const mine = (view.cards ?? []).filter((card) => belongsTo(card, kind, itemId))

  return (view.days ?? []).map((day) => ({
    day,
    cards: layOutDay(mine, day, periods, week),
  }))
}

/** The things a view can show, with the label of each, for the item picker. */
export function itemsOf(view, kind) {
  if (!view) {
    return []
  }
  if (kind === 'teacher') {
    return (view.teachers ?? []).map((one) => ({
      id: one.id,
      label: `${one.code} — ${one.name}`,
      short: one.code,
    }))
  }
  if (kind === 'room') {
    return (view.rooms ?? []).map((one) => ({ id: one.id, label: one.name, short: one.name }))
  }
  return (view.classes ?? []).map((one) => ({
    id: one.id,
    label: `${one.code} — ${one.name}`,
    short: one.code,
  }))
}

/** The group a card is for, as a name, or null for a whole-class card. */
export function groupNameOf(view, card) {
  const audience = (card.audiences ?? []).find((one) => one.group_id)
  if (!audience) {
    return null
  }
  for (const klass of view.classes ?? []) {
    for (const division of klass.divisions ?? []) {
      const group = (division.groups ?? []).find((one) => one.id === audience.group_id)
      if (group) {
        return group.name
      }
    }
  }
  return null
}

/** The two lines a card shows, which differ per view (Part 7.4). */
export function cardLines(view, card, kind) {
  const teacherCodes = (card.teacher_ids ?? [])
    .map((id) => (view.teachers ?? []).find((one) => one.id === id))
    .filter(Boolean)
    .map((one) => one.code)

  const classCodes = (card.audiences ?? [])
    .map((audience) => (view.classes ?? []).find((one) => one.id === audience.class_id))
    .filter(Boolean)
    .map((one) => one.code)

  const room = card.placement
    ? (view.rooms ?? []).find((one) => one.id === card.placement.room_id)
    : null

  const group = groupNameOf(view, card)
  const first = group ? `${card.course.code} · ${group}` : card.course.code

  if (kind === 'teacher') {
    return [first, join([classCodes.join(', '), room?.name])]
  }
  if (kind === 'room') {
    return [first, join([classCodes.join(', '), teacherCodes.join(' ')])]
  }
  return [first, join([teacherCodes.join(' '), room?.name])]
}

function join(parts) {
  return parts.filter(Boolean).join(' · ')
}

/** "Mon 08:00–10:30" for the detail box. */
export function timeOf(view, card) {
  if (!card.placement) {
    return ''
  }
  const day = (view.days ?? []).find((one) => one.id === card.placement.day_id)
  const periods = view.periods ?? []
  const start = periods.findIndex((one) => one.id === card.placement.period_id)
  if (start < 0) {
    return day ? day.short_name : ''
  }
  const last = periods[Math.min(start + (card.length ?? 1) - 1, periods.length - 1)]
  return `${day ? day.short_name : ''} ${periods[start].start}–${last.end}`.trim()
}

/** The card ids the problems list blames, so the grid can mark them red. */
export function clashingCardIds(view) {
  const ids = new Set()
  ;(view?.problems ?? []).forEach((problem) => {
    ;(problem.card_ids ?? []).forEach((id) => ids.add(id))
  })
  return ids
}
