// Tests for the grid's positioning rules (IT-30).
//
// These are the cases Part 7.4 describes in words: a long card spans columns,
// two group cards share a cell, week A sits above week B, and each view picks
// its own cards.

import { describe, expect, it } from 'vitest'

import {
  belongsTo,
  buildColumns,
  cardLines,
  clashingCardIds,
  hasAlternateWeeks,
  itemsOf,
  LANE_ROWS,
  layOutDay,
  layOutWeek,
  runsInWeek,
  timeOf,
} from './layout.js'

const periods = [
  { id: 1, number: 1, start: '08:00', end: '09:15', starts_block: true, break_after: false },
  { id: 2, number: 2, start: '09:15', end: '10:30', starts_block: false, break_after: true },
  { id: 3, number: 3, start: '11:00', end: '12:15', starts_block: true, break_after: false },
  { id: 4, number: 4, start: '12:15', end: '13:30', starts_block: false, break_after: false },
]

const monday = { id: 1, name: 'Monday', short_name: 'Mon' }

const view = {
  days: [monday, { id: 2, name: 'Tuesday', short_name: 'Tue' }],
  periods,
  classes: [
    {
      id: 10,
      code: 'CSE1-S1',
      name: 'First semester',
      divisions: [{ id: 1, groups: [{ id: 100, name: '1A' }, { id: 101, name: '1B' }] }],
    },
    { id: 11, code: 'CSE1-S2', name: 'Second section', divisions: [] },
  ],
  teachers: [
    { id: 20, code: 'KH', name: 'Kind Helper' },
    { id: 21, code: 'AA', name: 'Able Teacher' },
  ],
  rooms: [
    { id: 30, name: 'R-101', kind: 'classroom', room_group_id: null },
    { id: 31, name: 'L-2', kind: 'lab', room_group_id: null },
  ],
  cards: [],
  problems: [],
}

function card(changes = {}) {
  return {
    card_id: 1,
    lesson_id: 1,
    course: { id: 1, code: 'CSE 4105', title: 'Networks', kind: 'theory', colour: null },
    length: 1,
    weeks: 'all',
    teacher_ids: [20],
    audiences: [{ class_id: 10, group_id: null, division_id: null }],
    room_mode: 'group',
    room_group_id: null,
    fixed: false,
    needs_confirmation: false,
    placement: { day_id: 1, period_id: 1, room_id: 30, locked: false },
    ...changes,
  }
}

describe('columns', () => {
  it('puts a narrow break column after a period that is followed by a break', () => {
    const columns = buildColumns(periods)

    expect(columns.map((column) => column.kind)).toEqual([
      'period',
      'period',
      'break',
      'period',
      'period',
    ])
  })
})

describe('which cards belong on a page', () => {
  it('keeps a card whose audience has this class', () => {
    expect(belongsTo(card(), 'class', 10)).toBe(true)
    expect(belongsTo(card(), 'class', 11)).toBe(false)
  })

  it('keeps a card this teacher teaches', () => {
    expect(belongsTo(card(), 'teacher', 20)).toBe(true)
    expect(belongsTo(card(), 'teacher', 21)).toBe(false)
  })

  it('keeps a card placed in this room', () => {
    expect(belongsTo(card(), 'room', 30)).toBe(true)
    expect(belongsTo(card(), 'room', 31)).toBe(false)
  })

  it('shows a joint lesson on both class pages', () => {
    const joint = card({
      audiences: [
        { class_id: 10, group_id: null },
        { class_id: 11, group_id: null },
      ],
    })

    expect(belongsTo(joint, 'class', 10)).toBe(true)
    expect(belongsTo(joint, 'class', 11)).toBe(true)
  })

  it('leaves an unplaced card off every room page', () => {
    expect(belongsTo(card({ placement: null }), 'room', 30)).toBe(false)
  })
})

describe('the week filter', () => {
  it('shows every card when the filter is Both', () => {
    expect(runsInWeek(card({ weeks: 'A' }), 'both')).toBe(true)
    expect(runsInWeek(card({ weeks: 'B' }), 'both')).toBe(true)
  })

  it('hides a week B card while week A is chosen', () => {
    expect(runsInWeek(card({ weeks: 'B' }), 'A')).toBe(false)
    expect(runsInWeek(card({ weeks: 'all' }), 'A')).toBe(true)
  })

  it('knows when a routine has no alternate week at all', () => {
    expect(hasAlternateWeeks([card()])).toBe(false)
    expect(hasAlternateWeeks([card(), card({ card_id: 2, weeks: 'B' })])).toBe(true)
  })
})

describe('laying out one day', () => {
  it('gives a two-period card two columns', () => {
    const [placed] = layOutDay([card({ length: 2 })], monday, periods, 'both')

    expect(placed.columnStart).toBe(1)
    expect(placed.columnSpan).toBe(2)
  })

  it('starts a card after the break in the column after the break', () => {
    const [placed] = layOutDay(
      [card({ placement: { day_id: 1, period_id: 3, room_id: 30, locked: false } })],
      monday,
      periods,
      'both',
    )

    // Period, period, break, then this one: the fourth column.
    expect(placed.columnStart).toBe(4)
  })

  it('splits a cell in half between two group cards', () => {
    const groupA = card({ card_id: 1, audiences: [{ class_id: 10, group_id: 100 }] })
    const groupB = card({ card_id: 2, audiences: [{ class_id: 10, group_id: 101 }] })

    const placed = layOutDay([groupA, groupB], monday, periods, 'both')

    expect(placed).toHaveLength(2)
    expect(placed.every((one) => one.share === 0.5)).toBe(true)
    expect(placed.map((one) => one.lane)).toEqual([0, 1])
    // Half of the twelve rows each, so the two halves meet in the middle.
    expect(placed.map((one) => [one.rowStart, one.rowSpan])).toEqual([
      [1, 6],
      [7, 6],
    ])
  })

  it('gives a card that shares with nobody all twelve rows', () => {
    const [placed] = layOutDay([card()], monday, periods, 'both')

    expect(placed.rowStart).toBe(1)
    expect(placed.rowSpan).toBe(LANE_ROWS)
  })

  it('splits a cell into three whole parts', () => {
    const three = [1, 2, 3].map((id) =>
      card({ card_id: id, audiences: [{ class_id: 10, group_id: 100 + id }] }),
    )

    const placed = layOutDay(three, monday, periods, 'both')

    expect(placed.map((one) => [one.rowStart, one.rowSpan])).toEqual([
      [1, 4],
      [5, 4],
      [9, 4],
    ])
  })

  it('puts the week A card above its week B partner', () => {
    const weekA = card({ card_id: 1, weeks: 'A' })
    const weekB = card({ card_id: 2, weeks: 'B' })

    const placed = layOutDay([weekB, weekA], monday, periods, 'both')

    expect(placed[0].card.weeks).toBe('A')
    expect(placed[0].lane).toBe(0)
    expect(placed[1].card.weeks).toBe('B')
  })

  it('gives the remaining card the whole cell when one week is chosen', () => {
    const weekA = card({ card_id: 1, weeks: 'A' })
    const weekB = card({ card_id: 2, weeks: 'B' })

    const placed = layOutDay([weekA, weekB], monday, periods, 'A')

    expect(placed).toHaveLength(1)
    expect(placed[0].share).toBe(1)
  })

  it('leaves cards of another day alone', () => {
    const tuesday = card({ placement: { day_id: 2, period_id: 1, room_id: 30, locked: false } })

    expect(layOutDay([tuesday], monday, periods, 'both')).toHaveLength(0)
  })

  it('shows three cards and counts the rest when a cell is crowded', () => {
    const many = [1, 2, 3, 4, 5].map((id) =>
      card({ card_id: id, audiences: [{ class_id: 10, group_id: 100 + id }] }),
    )

    const placed = layOutDay(many, monday, periods, 'both')

    expect(placed).toHaveLength(3)
    expect(placed[2].hiddenCount).toBe(2)
    expect(placed[0].hiddenCount).toBe(0)
  })

  it('treats cards that merely touch through a third one as one stack', () => {
    const first = card({ card_id: 1, length: 2 })
    const second = card({
      card_id: 2,
      placement: { day_id: 1, period_id: 2, room_id: 30, locked: false },
    })

    const placed = layOutDay([first, second], monday, periods, 'both')

    expect(placed.every((one) => one.lanes === 2)).toBe(true)
  })
})

describe('laying out the week', () => {
  it('returns one entry per day', () => {
    const laid = layOutWeek({ ...view, cards: [card()] }, { view: 'class', itemId: 10 })

    expect(laid).toHaveLength(2)
    expect(laid[0].cards).toHaveLength(1)
    expect(laid[1].cards).toHaveLength(0)
  })

  it('returns nothing until an item is chosen', () => {
    expect(layOutWeek(view, { view: 'class', itemId: null })).toEqual([])
  })
})

describe('what a card says', () => {
  it('shows teacher codes and the room on a class page', () => {
    expect(cardLines(view, card(), 'class')).toEqual(['CSE 4105', 'KH · R-101'])
  })

  it('shows the class and the room on a teacher page', () => {
    expect(cardLines(view, card(), 'teacher')).toEqual(['CSE 4105', 'CSE1-S1 · R-101'])
  })

  it('shows the class and the teachers on a room page', () => {
    expect(cardLines(view, card(), 'room')).toEqual(['CSE 4105', 'CSE1-S1 · KH'])
  })

  it('adds the group name to the first line of a group card', () => {
    const groupCard = card({ audiences: [{ class_id: 10, group_id: 100 }] })

    expect(cardLines(view, groupCard, 'class')[0]).toBe('CSE 4105 · 1A')
  })

  it('writes the time of a two-period card from its first and last period', () => {
    expect(timeOf(view, card({ length: 2 }))).toBe('Mon 08:00–10:30')
  })
})

describe('the item picker', () => {
  it('lists classes, teachers or rooms with a label each', () => {
    expect(itemsOf(view, 'class')[0].label).toBe('CSE1-S1 — First semester')
    expect(itemsOf(view, 'teacher')[0].label).toBe('KH — Kind Helper')
    expect(itemsOf(view, 'room')[0].label).toBe('R-101')
  })
})

describe('problems', () => {
  it('collects the cards every problem blames', () => {
    const withProblems = { ...view, problems: [{ rule: 'H3', card_ids: [1, 2], text: 'x' }] }

    expect(clashingCardIds(withProblems)).toEqual(new Set([1, 2]))
  })
})
