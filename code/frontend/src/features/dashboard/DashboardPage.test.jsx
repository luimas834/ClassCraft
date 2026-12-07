// Tests for the dashboard checklist (IT-35).

import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import DashboardPage, { isEmpty, WELCOME } from './DashboardPage.jsx'
import { firstOpenStep } from './Checklist.jsx'
import { api } from '../../api/client.js'

vi.mock('../../api/client.js', () => ({
  api: { get: vi.fn(), post: vi.fn(), patch: vi.fn() },
  ApiError: class ApiError extends Error {},
}))

const STEPS = [
  { key: 'data', title: 'Enter or import data', state: 'done', hint: '6 teachers · 5 rooms', route: '/app/data/lessons' },
  { key: 'time_off', title: 'Collect time off (optional)', state: 'done', hint: '2 of 6', route: '/app/data/time-off' },
  { key: 'rules', title: 'Set the rules', state: 'done', hint: '', route: '/app/rules' },
  { key: 'check', title: 'Check data', state: 'todo', hint: 'Not checked since last edit', route: '/app/generate' },
  { key: 'generate', title: 'Generate', state: 'todo', hint: 'No routine yet', route: '/app/generate' },
  { key: 'publish', title: 'Review and publish', state: 'todo', hint: 'Nothing is published yet', route: '/app/routines' },
]

const FULL = {
  counts: { teachers: 6, rooms: 5, classes: 3, courses: 8, lessons: 20, cards: 30 },
  needs_confirmation: 12,
  availability: { submitted: 2, total: 6, window_open: false, deadline: null },
  last_check: null,
  active_job: null,
  latest_draft: null,
  published: null,
  steps: STEPS,
  recent_activity: [
    { id: 1, user: 'A. Herok', action: 'routine.published', summary: 'Published v3', created_at: '2027-01-12T10:00:00Z' },
  ],
}

const EMPTY = {
  counts: { teachers: 0, rooms: 0, classes: 0, courses: 0, lessons: 0, cards: 0 },
  needs_confirmation: 0,
  availability: { submitted: 0, total: 0, window_open: false, deadline: null },
  last_check: null,
  active_job: null,
  latest_draft: null,
  published: null,
  steps: STEPS,
  recent_activity: [],
}

function show() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter>
        <DashboardPage />
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

function answerWith(dashboard) {
  api.get.mockImplementation((path) => {
    if (path === '/dashboard') return Promise.resolve(dashboard)
    if (path === '/jobs/active') return Promise.resolve(null)
    return Promise.resolve(null)
  })
}

beforeEach(() => {
  vi.clearAllMocks()
})

describe('an empty database', () => {
  it('knows when nothing has been entered', () => {
    expect(isEmpty(EMPTY.counts)).toBe(true)
    expect(isEmpty(FULL.counts)).toBe(false)
  })

  it('shows the welcome panel instead of the checklist', async () => {
    answerWith(EMPTY)

    show()

    expect(await screen.findByText(WELCOME)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Import data' })).toBeInTheDocument()
    expect(screen.queryByText('Getting your routine ready')).not.toBeInTheDocument()
  })
})

describe('which step is open', () => {
  it('opens the first one that is not done', () => {
    expect(firstOpenStep(STEPS)).toBe(3)
  })

  it('opens the last one when everything is done', () => {
    const allDone = STEPS.map((step) => ({ ...step, state: 'done' }))

    expect(firstOpenStep(allDone)).toBe(5)
  })
})

describe('the checklist', () => {
  it('shows the six steps with their counts', async () => {
    answerWith(FULL)

    show()

    expect(await screen.findByText('Enter or import data')).toBeInTheDocument()
    expect(screen.getByText('6 teachers · 5 rooms')).toBeInTheDocument()
    expect(screen.getByText('Review and publish')).toBeInTheDocument()
  })

  it('opens Check data, the first step that is not done', async () => {
    answerWith(FULL)

    show()

    expect(await screen.findByRole('button', { name: 'Check data' })).toBeInTheDocument()
  })

  it('lists what a check found, each with a Fix link', async () => {
    answerWith(FULL)
    api.post.mockResolvedValue({
      errors: 1,
      warnings: 0,
      items: [
        {
          code: 'PC-05',
          level: 'error',
          sentence: 'MTM must teach 18 periods but is available for 0.',
          fix: { label: 'Open', route: '/app/data/time-off?teacher=1' },
        },
      ],
    })

    show()
    await userEvent.click(await screen.findByRole('button', { name: 'Check data' }))

    expect(
      await screen.findByText('MTM must teach 18 periods but is available for 0.'),
    ).toBeInTheDocument()
  })

  it('asks before opening the availability window', async () => {
    answerWith(FULL)

    show()
    await userEvent.click(await screen.findByText('Collect time off (optional)'))
    await userEvent.click(screen.getByRole('button', { name: 'Open the window for teachers' }))

    expect(await screen.findByText('Open the window for teachers?')).toBeInTheDocument()
    expect(api.patch).not.toHaveBeenCalled()
  })
})

describe('the cards on the right', () => {
  it('says nothing is published yet', async () => {
    answerWith(FULL)

    show()

    expect(await screen.findByText('Nothing is published yet.')).toBeInTheDocument()
    expect(screen.getByText('No draft yet.')).toBeInTheDocument()
  })

  it('turns the published card amber when the data has moved on', async () => {
    answerWith({
      ...FULL,
      published: {
        id: 3,
        name: 'Routine v3',
        published_at: '2027-01-12T10:00:00Z',
        published_by: 'A. Herok',
        problems_now: 3,
      },
    })

    show()

    expect(await screen.findByText('3 problems after data changes')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Repair' })).toBeInTheDocument()
  })

  it('shows a green published card when the routine still fits', async () => {
    answerWith({
      ...FULL,
      published: {
        id: 3,
        name: 'Routine v3',
        published_at: '2027-01-12T10:00:00Z',
        published_by: 'A. Herok',
        problems_now: 0,
      },
    })

    show()

    expect(await screen.findByText('Fits the current data')).toBeInTheDocument()
  })

  it('lists what happened recently', async () => {
    answerWith(FULL)

    show()

    expect(await screen.findByText(/Published v3/)).toBeInTheDocument()
  })
})
