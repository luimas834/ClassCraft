// Tests for the routine page and the routines list (IT-30, IT-32).

import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import RoutinePage, { whyPublishIsOff } from './RoutinePage.jsx'
import RoutinesPage, { madeBy, publishedFirst } from './RoutinesPage.jsx'
import { api } from '../../api/client.js'

vi.mock('../../api/client.js', () => ({
  api: {
    get: vi.fn(),
    post: vi.fn(),
    patch: vi.fn(),
    delete: vi.fn(),
  },
  ApiError: class ApiError extends Error {},
}))

const view = {
  version: { id: 4, number: 4, name: 'Routine v4', status: 'draft', revision: 0, score: 42 },
  labels: { week_a: 'Week A', week_b: 'Week B' },
  days: [{ id: 1, name: 'Monday', short_name: 'Mon' }],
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
      lesson_id: 1,
      course: { id: 1, code: 'CSE 4105', title: 'Networks', kind: 'theory', colour: null },
      length: 1,
      weeks: 'all',
      teacher_ids: [20],
      audiences: [{ class_id: 10, group_id: null }],
      room_mode: 'group',
      fixed: false,
      needs_confirmation: false,
      placement: { day_id: 1, period_id: 1, room_id: 30, locked: false },
    },
  ],
  problems: [],
}

function show(ui, address = '/app/routines/4') {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={[address]}>
        <Routes>
          <Route path="/app/routines" element={ui} />
          <Route path="/app/routines/:id" element={ui} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

beforeEach(() => {
  vi.clearAllMocks()
})

describe('why publishing is blocked', () => {
  it('says nothing when the routine is clean', () => {
    expect(whyPublishIsOff(0, 0)).toBeNull()
  })

  it('names both numbers when both are wrong', () => {
    expect(whyPublishIsOff(3, 2)).toBe('Fix 3 problems and place 2 cards before publishing')
  })
})

describe('the routine page', () => {
  it('draws the grid of the chosen class', async () => {
    api.get.mockResolvedValue(view)

    show(<RoutinePage />, '/app/routines/4?view=class&id=10')

    expect(await screen.findByText('CSE 4105')).toBeInTheDocument()
    expect(screen.getByText('Routine v4')).toBeInTheDocument()
    expect(screen.getByText('No problems')).toBeInTheDocument()
  })

  it('asks for a class before it draws anything', async () => {
    api.get.mockResolvedValue({ ...view, classes: [...view.classes, { id: 11, code: 'CSE1-S2', name: 'x', divisions: [] }] })

    show(<RoutinePage />, '/app/routines/4')

    // The same words are on the empty state and in the picker's first option.
    expect(await screen.findAllByText('Choose a class…')).not.toHaveLength(0)
    expect(screen.getByText('Pick one from the list above to see its routine.')).toBeInTheDocument()
  })

  it('counts the problems and the unplaced cards', async () => {
    api.get.mockResolvedValue({
      ...view,
      cards: [...view.cards, { ...view.cards[0], card_id: 2, placement: null }],
      problems: [{ rule: 'H3', card_ids: [1], text: 'A clash' }],
    })

    show(<RoutinePage />, '/app/routines/4?view=class&id=10')

    expect(await screen.findByText('1 problems')).toBeInTheDocument()
    expect(screen.getByText('1 unplaced')).toBeInTheDocument()
  })

  it('does not offer Publish while the routine has problems', async () => {
    api.get.mockResolvedValue({
      ...view,
      problems: [{ rule: 'H3', card_ids: [1], text: 'A clash' }],
    })

    show(<RoutinePage />, '/app/routines/4?view=class&id=10')

    expect(await screen.findByRole('button', { name: 'Publish…' })).toBeDisabled()
  })

  it('says a published routine cannot be changed', async () => {
    api.get.mockResolvedValue({ ...view, version: { ...view.version, status: 'published' } })

    show(<RoutinePage />, '/app/routines/4?view=class&id=10')

    expect(
      await screen.findByText('This routine is published and cannot be changed.'),
    ).toBeInTheDocument()
  })

  it('shows the error state when the routine cannot be read', async () => {
    api.get.mockRejectedValue(Object.assign(new Error('no'), { status: 500 }))

    show(<RoutinePage />, '/app/routines/4')

    expect(await screen.findByText('Could not load the routine.')).toBeInTheDocument()
  })
})

describe('the Made by column', () => {
  const all = [
    { id: 1, number: 3, source: 'generated', created_by_name: 'A. Herok' },
    { id: 2, number: 4, source: 'repair', parent_id: 1, created_by_name: 'M. Tasnim' },
  ]

  it('names the source and the person', () => {
    expect(madeBy(all[0], all)).toBe('Generated · A. Herok')
  })

  it('says which version a repair came from', () => {
    expect(madeBy(all[1], all)).toBe('Repair of v3 · M. Tasnim')
  })
})

describe('the order of the list', () => {
  it('puts the published routine first', () => {
    const rows = [
      { id: 1, status: 'draft' },
      { id: 2, status: 'published' },
    ]

    expect(publishedFirst(rows).map((one) => one.id)).toEqual([2, 1])
  })
})

describe('the routines list', () => {
  it('shows every version with its status', async () => {
    api.get.mockResolvedValue([
      {
        id: 1,
        number: 1,
        name: 'Current routine (from aSc)',
        status: 'published',
        source: 'import',
        score: 47,
        problems: 0,
        unplaced: 0,
        created_at: '2027-01-12T10:40:00Z',
        created_by_name: 'A. Herok',
      },
      {
        id: 2,
        number: 2,
        name: 'Routine v2',
        status: 'draft',
        source: 'generated',
        score: 42,
        problems: 0,
        unplaced: 0,
        created_at: '2027-01-14T09:12:00Z',
        created_by_name: 'M. Tasnim',
      },
    ])

    show(<RoutinesPage />, '/app/routines')

    expect(await screen.findByText('Current routine (from aSc)')).toBeInTheDocument()
    expect(screen.getByText('Published')).toBeInTheDocument()
    expect(screen.getByText('Draft')).toBeInTheDocument()
  })

  it('will not delete the published routine', async () => {
    api.get.mockResolvedValue([
      {
        id: 1,
        number: 1,
        name: 'Routine v1',
        status: 'published',
        source: 'generated',
        problems: 0,
        unplaced: 0,
        created_at: '2027-01-12T10:40:00Z',
      },
    ])

    show(<RoutinesPage />, '/app/routines')

    expect(await screen.findByRole('button', { name: 'Delete' })).toBeDisabled()
  })

  it('offers Generate when there is nothing yet', async () => {
    api.get.mockResolvedValue([])

    show(<RoutinesPage />, '/app/routines')

    expect(await screen.findByText('No routines yet. Generate your first one.')).toBeInTheDocument()
  })

  it('asks before deleting a draft', async () => {
    api.get.mockResolvedValue([
      {
        id: 2,
        number: 2,
        name: 'Routine v2',
        status: 'draft',
        source: 'generated',
        problems: 0,
        unplaced: 0,
        created_at: '2027-01-14T09:12:00Z',
      },
    ])

    show(<RoutinesPage />, '/app/routines')
    await userEvent.click(await screen.findByRole('button', { name: 'Delete' }))

    await waitFor(() => {
      expect(screen.getByText('Delete Routine v2?')).toBeInTheDocument()
    })
    expect(api.delete).not.toHaveBeenCalled()
  })
})
