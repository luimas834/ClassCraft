import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { installBackend, someone } from '../../test/backend.js'
import { renderApp } from '../../test/renderApp.jsx'

afterEach(() => {
  vi.unstubAllGlobals()
})

const GRID = {
  days: [
    { id: 1, name: 'Monday', short_name: 'Mon', sort_order: 1, is_active: true },
    { id: 2, name: 'Tuesday', short_name: 'Tue', sort_order: 2, is_active: true },
    { id: 6, name: 'Saturday', short_name: 'Sat', sort_order: 6, is_active: false },
  ],
  periods: [
    { id: 11, number: 1, start_time: '08:00:00', end_time: '09:15:00', starts_block: true, break_after: false },
    { id: 12, number: 2, start_time: '09:15:00', end_time: '10:30:00', starts_block: false, break_after: false },
  ],
}

const TEACHER_SUMMARY = [
  { id: 5, label: 'AKH — Someone K H', unavailable: 2, preferred: 1, submitted_at: '2027-01-03' },
  { id: 6, label: 'ARMK — Someone R M K', unavailable: 0, preferred: 0, submitted_at: null },
]

const ROOM_SUMMARY = [{ id: 40, label: 'L-1', unavailable: 0, preferred: 0, submitted_at: null }]

const TEACHER_GRID = {
  owner: 'teacher',
  id: 5,
  cells: [
    { day_id: 1, period_id: 11, status: 'unavailable', reason: null },
    { day_id: 1, period_id: 12, status: 'unavailable', reason: null },
    { day_id: 2, period_id: 11, status: 'preferred', reason: null },
  ],
  submitted_at: '2027-01-03T10:00:00Z',
}

function open(address = '/app/data/time-off', handlers = {}) {
  const calls = installBackend({
    'GET /auth/me': { status: 200, body: someone() },
    'GET /grid': { status: 200, body: GRID },
    'GET /time-off/summary': ({ query }) => ({
      status: 200,
      body: query.owner === 'teacher' ? TEACHER_SUMMARY : ROOM_SUMMARY,
    }),
    'GET /time-off': { status: 200, body: TEACHER_GRID },
    'PUT /time-off': { status: 200, body: TEACHER_GRID },
    ...handlers,
  })
  const view = renderApp(address)
  return { ...view, calls }
}

describe('SCR-17 Time off', () => {
  it('asks for somebody to be chosen before showing a grid', async () => {
    open()

    expect(await screen.findByText('Choose a teacher on the left.')).toBeInTheDocument()
  })

  it('summarises each teacher and marks the ones who submitted', async () => {
    open()

    expect(await screen.findByText('2 off · 1 pref')).toBeInTheDocument()
    expect(screen.getByText('—')).toBeInTheDocument()
    expect(screen.getByTitle('Submitted by the teacher')).toBeInTheDocument()
  })

  it('opens the grid of the teacher named in the address', async () => {
    open('/app/data/time-off?teacher=5')

    expect(
      await screen.findByRole('heading', { name: 'AKH — Someone K H' }),
    ).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Monday, period 1' })).toHaveAttribute(
      'title',
      'unavailable',
    )
    expect(screen.getByRole('button', { name: 'Tuesday, period 1' })).toHaveAttribute(
      'title',
      'preferred',
    )
  })

  it('leaves the days that are not taught in out of the grid', async () => {
    open('/app/data/time-off?teacher=5')

    expect(await screen.findByRole('button', { name: 'Paint Monday' })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Paint Saturday' })).not.toBeInTheDocument()
  })

  it('keeps Save and Discard changes dead until something is painted', async () => {
    const person = userEvent.setup()
    open('/app/data/time-off?teacher=5')

    const save = await screen.findByRole('button', { name: 'Save' })
    expect(save).toBeDisabled()
    expect(screen.getByRole('button', { name: 'Discard changes' })).toBeDisabled()

    await person.click(screen.getByRole('button', { name: 'Tuesday, period 2' }))
    await waitFor(() => expect(save).toBeEnabled())
  })

  it('sends only the cells that are not available', async () => {
    const person = userEvent.setup()
    const { calls } = open('/app/data/time-off?teacher=5')

    await person.click(await screen.findByRole('button', { name: 'Paint Tuesday' }))
    await person.click(screen.getByRole('button', { name: 'Save' }))

    await waitFor(() => {
      const sent = calls.find((call) => call.method === 'PUT' && call.path === '/time-off')
      expect(sent).toBeTruthy()
      expect(sent.query).toEqual({ owner: 'teacher', id: '5' })
      // Monday's two were already off; Tuesday's two were just painted.
      expect(sent.body.cells).toHaveLength(4)
    })
  })

  it('puts the saved week back when Discard changes is pressed', async () => {
    const person = userEvent.setup()
    open('/app/data/time-off?teacher=5')

    await person.click(await screen.findByRole('button', { name: 'Paint Tuesday' }))
    expect(screen.getByRole('button', { name: 'Tuesday, period 2' })).toHaveAttribute(
      'title',
      'unavailable',
    )

    await person.click(screen.getByRole('button', { name: 'Discard changes' }))
    await waitFor(() =>
      expect(screen.getByRole('button', { name: 'Tuesday, period 2' })).toHaveAttribute(
        'title',
        'available',
      ),
    )
  })

  it('asks before clearing the whole week', async () => {
    const person = userEvent.setup()
    open('/app/data/time-off?teacher=5')

    await person.click(await screen.findByRole('button', { name: 'Clear all' }))

    expect(
      await screen.findByText('Make AKH — Someone K H available all week?'),
    ).toBeInTheDocument()
  })

  it('asks before leaving unsaved painting behind', async () => {
    const person = userEvent.setup()
    open('/app/data/time-off?teacher=5')

    await person.click(await screen.findByRole('button', { name: 'Paint Tuesday' }))
    await person.click(screen.getByRole('button', { name: /^ARMK/ }))

    expect(await screen.findByText('Discard your changes?')).toBeInTheDocument()
  })

  it('has no Preferred brush and a Reason field on the Rooms tab', async () => {
    const person = userEvent.setup()
    open('/app/data/time-off', {
      'GET /time-off': {
        status: 200,
        body: { owner: 'room', id: 40, cells: [], submitted_at: null },
      },
    })

    await person.click(await screen.findByRole('tab', { name: 'Rooms' }))
    await person.click(await screen.findByRole('button', { name: /^L-1/ }))

    expect(await screen.findByLabelText('Reason')).toBeInTheDocument()
    expect(screen.queryByRole('radio', { name: 'Preferred' })).not.toBeInTheDocument()
  })

  it('narrows the left list as the committee types', async () => {
    const person = userEvent.setup()
    open()

    await person.type(await screen.findByLabelText('Search'), 'ARMK')

    await waitFor(() =>
      expect(screen.queryByRole('button', { name: /^AKH/ })).not.toBeInTheDocument(),
    )
    expect(screen.getByRole('button', { name: /^ARMK/ })).toBeInTheDocument()
  })
})
