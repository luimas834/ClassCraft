import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { installBackend, pageOf, someone } from '../../test/backend.js'
import { renderApp } from '../../test/renderApp.jsx'

afterEach(() => {
  vi.unstubAllGlobals()
})

const COURSES = [
  { id: 5, code: 'CSE 4108', title: 'Structured Programming Lab', kind: 'lab', colour: null },
  { id: 6, code: 'CSE 4105', title: 'Algorithms', kind: 'theory', colour: null },
]

const CLASSES = [
  {
    id: 1,
    code: 'CSE1-S1',
    name: 'First semester, section 1',
    kind: 'regular',
    size: 60,
    sort_order: 1,
    lesson_count: 2,
    periods_per_week: 4,
    divisions: [
      {
        id: 2,
        name: null,
        sort_order: 1,
        groups: [
          { id: 21, name: '1A', size: 30 },
          { id: 22, name: '1B', size: 30 },
        ],
      },
    ],
  },
  {
    id: 3,
    code: 'CSE1-S2',
    name: 'First semester, section 2',
    kind: 'regular',
    size: 58,
    sort_order: 2,
    lesson_count: 0,
    periods_per_week: 0,
    divisions: [],
  },
]

const TEACHERS = [
  { id: 31, code: 'SRR', name: 'Someone R R', is_external: false, is_active: true, lesson_count: 1 },
  { id: 32, code: 'SAZ', name: 'Someone A Z', is_external: false, is_active: true, lesson_count: 0 },
]

const GROUPS = [{ id: 9, name: 'CSE labs', kind: 'lab', room_count: 6 }]

const ROOMS = [{ id: 40, name: 'L-1', kind: 'lab', room_group_id: 9, capacity: 30, is_active: true }]

const GRID = {
  days: [
    { id: 1, name: 'Monday', short_name: 'Mon', sort_order: 1, is_active: true },
    { id: 2, name: 'Tuesday', short_name: 'Tue', sort_order: 2, is_active: true },
  ],
  periods: [
    {
      id: 11,
      number: 1,
      start_time: '08:00:00',
      end_time: '09:15:00',
      starts_block: true,
      break_after: false,
    },
    {
      id: 12,
      number: 2,
      start_time: '09:15:00',
      end_time: '10:30:00',
      starts_block: false,
      break_after: false,
    },
    {
      id: 13,
      number: 3,
      start_time: '10:30:00',
      end_time: '11:45:00',
      starts_block: true,
      break_after: false,
    },
  ],
}

const LAB = {
  id: 100,
  course: COURSES[0],
  teacher_ids: [31],
  teachers: [TEACHERS[0]],
  audiences: [
    { class_id: 1, class_code: 'CSE1-S1', class_name: 'First', group_id: 21, group_name: '1A' },
  ],
  length_periods: 2,
  per_week: 2,
  week_pattern: 'all',
  room_mode: 'group',
  room_group_id: 9,
  room_group_name: 'CSE labs',
  fixed_room_id: null,
  fixed_room_name: null,
  allow_same_day: false,
  note: null,
  needs_confirmation: null,
  cards: [
    { id: 501, ordinal: 1, fixed_day_id: null, fixed_period_id: null, fixed_reason: null },
    { id: 502, ordinal: 2, fixed_day_id: null, fixed_period_id: null, fixed_reason: null },
  ],
  removed_placements: 0,
}

const UNSURE = {
  ...LAB,
  id: 101,
  course: COURSES[1],
  length_periods: 1,
  per_week: 1,
  needs_confirmation: 'group inferred from card position',
  cards: [{ id: 601, ordinal: 1, fixed_day_id: 1, fixed_period_id: 11, fixed_reason: 'external' }],
}

function lessonPage(items) {
  return { ...pageOf(items), cards_per_week: 307 }
}

/** The table row of one lesson, so a query cannot hit the other row. */
async function rowOf(code) {
  const cell = await screen.findByText(code)
  return within(cell.closest('tr'))
}

function open(handlers = {}) {
  const calls = installBackend({
    'GET /auth/me': { status: 200, body: someone() },
    'GET /lessons': { status: 200, body: lessonPage([LAB, UNSURE]) },
    'GET /courses': { status: 200, body: pageOf(COURSES) },
    'GET /classes': { status: 200, body: pageOf(CLASSES) },
    'GET /teachers': { status: 200, body: pageOf(TEACHERS) },
    'GET /room-groups': { status: 200, body: GROUPS },
    'GET /rooms': { status: 200, body: pageOf(ROOMS) },
    'GET /grid': { status: 200, body: GRID },
    ...handlers,
  })
  const view = renderApp('/app/data/lessons')
  return { ...view, calls }
}

describe('SCR-15 Lessons', () => {
  it('counts the lessons and the cards in the title', async () => {
    open()

    expect(
      await screen.findByRole('heading', { name: 'Lessons · 307 cards per week (2)' }),
    ).toBeInTheDocument()
  })

  it('shows the class chips, the length and the room of each lesson', async () => {
    open()

    const row = await rowOf('CSE 4108')
    expect(row.getByText('CSE1-S1 · 1A')).toBeInTheDocument()
    expect(row.getByText('2 periods × 2 per week')).toBeInTheDocument()
    expect(row.getByText('Any CSE labs')).toBeInTheDocument()
    expect(row.getByText('Every week')).toBeInTheDocument()
  })

  it('marks a pinned card and a lesson that needs confirmation', async () => {
    open()

    expect(await screen.findByLabelText('Has a fixed slot')).toBeInTheDocument()
    expect(screen.getByText('?')).toBeInTheDocument()
  })

  it('asks the server for only the lessons that need confirmation', async () => {
    const person = userEvent.setup()
    const { calls } = open()

    await person.click(await screen.findByRole('switch', { name: 'Needs confirmation' }))

    await waitFor(() => {
      const asked = calls.filter((call) => call.path === '/lessons')
      expect(asked[asked.length - 1].query.needs_confirmation).toBe('true')
    })
  })

  it('keeps Save dead until the course, a class and the room are given', async () => {
    const person = userEvent.setup()
    open()

    await person.click(await screen.findByRole('button', { name: 'Add lesson' }))
    // Scoped to the dialog: the screen behind it carries filters of the same
    // names, and touching one of those dismisses the dialog.
    const form = within(await screen.findByRole('dialog'))
    const save = form.getByRole('button', { name: 'Save' })
    expect(save).toBeDisabled()

    await person.selectOptions(form.getByLabelText(/^Course/), '5')
    expect(save).toBeDisabled()

    await person.selectOptions(form.getByLabelText('Class 1'), '1')
    expect(save).toBeDisabled()

    await person.selectOptions(form.getByLabelText(/^Room/), '9')
    await waitFor(() => expect(save).toBeEnabled())
  })

  it('says so when the same class is listed twice', async () => {
    const person = userEvent.setup()
    open()

    await person.click(await screen.findByRole('button', { name: 'Add lesson' }))
    const form = within(await screen.findByRole('dialog'))

    await person.selectOptions(form.getByLabelText('Class 1'), '1')
    await person.click(form.getByRole('button', { name: 'Add another class' }))
    await person.selectOptions(form.getByLabelText('Class 2'), '1')

    // Both rows name the same class, so both of them say so.
    const said = await form.findAllByText('This class is listed twice.')
    expect(said).toHaveLength(2)
    expect(form.getByRole('button', { name: 'Save' })).toBeDisabled()
  })

  it('offers only block-start periods to a two-period lesson', async () => {
    const person = userEvent.setup()
    open()

    const row = await rowOf('CSE 4108')
    await person.click(row.getByRole('button', { name: 'Edit' }))

    const form = within(await screen.findByRole('dialog'))
    await person.click(form.getByRole('button', { name: /Fixed time/ }))

    const periods = within(form.getByLabelText('Card 1 period'))
    // Periods 1 and 3 start a block in this grid; period 2 does not.
    expect(periods.getByRole('option', { name: '1' })).toBeInTheDocument()
    expect(periods.getByRole('option', { name: '3' })).toBeInTheDocument()
    expect(periods.queryByRole('option', { name: '2' })).not.toBeInTheDocument()
  })

  it('names the periods a long lesson may start at', async () => {
    const person = userEvent.setup()
    open()

    const row = await rowOf('CSE 4108')
    await person.click(row.getByRole('button', { name: 'Edit' }))

    const form = within(await screen.findByRole('dialog'))
    await person.click(form.getByRole('button', { name: /Fixed time/ }))

    expect(
      await form.findByText('A 2-period lesson can start only at period 1 or 3.'),
    ).toBeInTheDocument()
  })

  it('opens Duplicate as a new lesson, filled in but with no id', async () => {
    const person = userEvent.setup()
    const { calls } = open({ 'POST /lessons': { status: 201, body: { ...LAB, id: 777 } } })

    const row = await rowOf('CSE 4108')
    await person.click(row.getByRole('button', { name: 'Duplicate' }))

    const form = within(await screen.findByRole('dialog'))
    expect(form.getByRole('heading', { name: 'Add lesson' })).toBeInTheDocument()

    await person.click(form.getByRole('button', { name: 'Save' }))

    await waitFor(() => {
      const sent = calls.find((call) => call.method === 'POST' && call.path === '/lessons')
      expect(sent).toBeTruthy()
      expect(sent.body.course_id).toBe(5)
      expect(sent.body.per_week).toBe(2)
    })
  })

  it('asks before taking cards away when Times per week drops', async () => {
    const person = userEvent.setup()
    open({ 'PUT /lessons/100': { status: 200, body: { ...LAB, per_week: 1 } } })

    const row = await rowOf('CSE 4108')
    await person.click(row.getByRole('button', { name: 'Edit' }))

    const form = within(await screen.findByRole('dialog'))
    const perWeek = form.getByLabelText(/^Times per week/)
    await person.clear(perWeek)
    await person.type(perWeek, '1')
    await person.click(form.getByRole('button', { name: 'Save' }))

    expect(
      await screen.findByText(
        'Reduce to 1 per week? 1 placed cards will be removed from draft routines.',
      ),
    ).toBeInTheDocument()
  })

  it('offers Mark as confirmed on a lesson that needs it', async () => {
    const person = userEvent.setup()
    open({
      'POST /lessons/101/confirm': { status: 200, body: { ...UNSURE, needs_confirmation: null } },
    })

    const row = await rowOf('CSE 4105')
    await person.click(row.getByRole('button', { name: 'Edit' }))

    expect(
      await screen.findByText('Needs confirmation: group inferred from card position'),
    ).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Mark as confirmed' })).toBeInTheDocument()
  })

  it('counts the cards in the delete question', async () => {
    const person = userEvent.setup()
    open()

    const row = await rowOf('CSE 4108')
    await person.click(row.getByRole('button', { name: 'Delete' }))

    expect(await screen.findByText('Delete this lesson?')).toBeInTheDocument()
    expect(screen.getByText(/Its 2 cards will be removed/)).toBeInTheDocument()
  })

  it('shows the empty state with the sentence that explains a lesson', async () => {
    open({ 'GET /lessons': { status: 200, body: lessonPage([]) } })

    expect(await screen.findByText('No lessons yet.')).toBeInTheDocument()
    expect(
      screen.getByText('A lesson says which teacher teaches which course to which class.'),
    ).toBeInTheDocument()
  })
})
