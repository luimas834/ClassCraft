// Tests for the public routine page and the phone layout (IT-33).

import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import PublicRoutinePage, { NOT_PUBLISHED, readChoice, rememberChoice } from './PublicRoutinePage.jsx'
import DayList, { lessonsOfDay, todayIndex } from '../../components/grid/DayList.jsx'
import { api } from '../../api/client.js'

vi.mock('../../api/client.js', () => ({
  api: { get: vi.fn(), post: vi.fn() },
  ApiError: class ApiError extends Error {},
}))

const days = [
  { id: 1, name: 'Monday', short_name: 'Mon' },
  { id: 2, name: 'Tuesday', short_name: 'Tue' },
]

const view = {
  version: { id: 1, number: 1, name: 'Routine v1', status: 'published' },
  labels: { week_a: 'Week A', week_b: 'Week B' },
  days,
  periods: [
    { id: 1, number: 1, start: '08:00', end: '09:15', starts_block: true, break_after: false },
    { id: 2, number: 2, start: '09:15', end: '10:30', starts_block: false, break_after: false },
  ],
  classes: [{ id: 10, code: 'CSE1-S1', name: 'First semester', divisions: [] }],
  teachers: [{ id: 20, code: 'KH', name: 'Kind Helper' }],
  rooms: [{ id: 30, name: 'R-101', kind: 'classroom', room_group_id: null }],
  cards: [
    {
      card_id: 1,
      course: { id: 1, code: 'CSE 4105', title: 'Networks', kind: 'theory', colour: null },
      length: 1,
      weeks: 'all',
      teacher_ids: [20],
      audiences: [{ class_id: 10, group_id: null }],
      placement: { day_id: 1, period_id: 1, room_id: 30, locked: false },
    },
    {
      card_id: 2,
      course: { id: 2, code: 'CSE 4106', title: 'Networks Lab', kind: 'lab', colour: null },
      length: 1,
      weeks: 'B',
      teacher_ids: [20],
      audiences: [{ class_id: 10, group_id: null }],
      placement: { day_id: 1, period_id: 2, room_id: 30, locked: false },
    },
  ],
  problems: [],
}

const info = {
  institution_name: 'Islamic University of Technology',
  department_name: 'Department of CSE',
  semester_name: 'Winter 2026',
  has_published: true,
  published_at: '2027-01-12T10:00:00Z',
}

function show(address = '/') {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={[address]}>
        <PublicRoutinePage />
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

function answerWith(routineAnswer) {
  api.get.mockImplementation((path) => {
    if (path === '/public/info') return Promise.resolve(info)
    if (path === '/public/routine') return routineAnswer
    return Promise.reject(new Error(`asked for ${path}, which is not public`))
  })
}

beforeEach(() => {
  vi.clearAllMocks()
  window.localStorage.clear()
})

afterEach(() => {
  window.localStorage.clear()
})

describe('what the page says when nothing is published', () => {
  it('asks the reader to come back later', async () => {
    answerWith(Promise.reject(Object.assign(new Error('none'), { status: 404 })))

    show()

    expect(await screen.findByText(NOT_PUBLISHED)).toBeInTheDocument()
  })
})

describe('the published routine', () => {
  it('draws the only class without being asked', async () => {
    answerWith(Promise.resolve(view))

    show()

    expect(await screen.findByText('CSE 4105')).toBeInTheDocument()
  })

  it('says when the routine was published', async () => {
    answerWith(Promise.resolve(view))

    show()

    expect(await screen.findByText(/Published 12\/01\/2027/)).toBeInTheDocument()
  })

  it('asks for nothing that needs a sign-in', async () => {
    answerWith(Promise.resolve(view))

    show()
    await screen.findByText('CSE 4105')

    const asked = api.get.mock.calls.map(([path]) => path)
    expect(asked.every((path) => path.startsWith('/public/'))).toBe(true)
  })
})

describe('what the browser remembers', () => {
  it('keeps the last choice and reads it back', () => {
    rememberChoice({ view: 'teacher', itemId: '20' })

    expect(readChoice()).toEqual({ view: 'teacher', itemId: '20' })
  })

  it('forgets quietly when the browser refuses to store anything', () => {
    const refuse = vi.spyOn(window.localStorage.__proto__, 'getItem').mockImplementation(() => {
      throw new Error('refused')
    })

    expect(readChoice()).toBeNull()

    refuse.mockRestore()
  })
})

describe('the day list on a phone', () => {
  it('puts the lessons of one day in time order', () => {
    const lessons = lessonsOfDay(view, view.cards, days[0], 'both')

    expect(lessons.map((one) => one.card.card_id)).toEqual([1, 2])
  })

  it('opens on today when today is a teaching day', () => {
    const monday = new Date('2026-12-07T09:00:00')

    expect(todayIndex(days, monday)).toBe(0)
  })

  it('falls back to the first day when today is not one', () => {
    const sunday = new Date('2026-12-06T09:00:00')

    expect(todayIndex(days, sunday)).toBe(0)
  })

  it('shows the week badge of an alternate-week lesson', () => {
    // The list opens on today, and both lessons of this fixture are on
    // Monday, so the clock is pinned to a Monday. Without that the test
    // passes once a week and fails on the other six days.
    vi.useFakeTimers()
    vi.setSystemTime(new Date('2026-12-07T09:00:00'))

    try {
      render(
        <MemoryRouter>
          <DayList view={view} cards={view.cards} viewKind="class" week="both" />
        </MemoryRouter>,
      )

      expect(screen.getByText('B')).toBeInTheDocument()
      expect(screen.getByText('08:00–09:15')).toBeInTheDocument()
    } finally {
      vi.useRealTimers()
    }
  })

  it('says plainly when a day is empty', () => {
    render(
      <MemoryRouter>
        <DayList view={view} cards={[]} viewKind="class" week="both" />
      </MemoryRouter>,
    )

    expect(screen.getByText(/Nothing on/)).toBeInTheDocument()
  })
})
