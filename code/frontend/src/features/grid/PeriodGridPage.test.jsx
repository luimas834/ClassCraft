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

function open(handlers = {}) {
  const calls = installBackend({
    'GET /auth/me': { status: 200, body: someone() },
    'GET /grid': { status: 200, body: GRID },
    ...handlers,
  })
  const view = renderApp('/app/data/grid')
  return { ...view, calls }
}

describe('SCR-16 Period grid', () => {
  it('warns that a change can remove placed cards', async () => {
    open()

    expect(
      await screen.findByText('Changing the grid can remove placed cards from draft routines.'),
    ).toBeInTheDocument()
  })

  it('keeps Save changes dead until something changes', async () => {
    const person = userEvent.setup()
    open()

    const save = await screen.findByRole('button', { name: 'Save changes' })
    expect(save).toBeDisabled()
    expect(screen.getByRole('button', { name: 'Discard changes' })).toBeDisabled()

    await person.click(screen.getByLabelText('Break after period 2'))
    await waitFor(() => expect(save).toBeEnabled())
  })

  it('moves the break in the preview when Break after is ticked', async () => {
    const person = userEvent.setup()
    open()

    const preview = await screen.findByLabelText('Preview')
    expect(preview).not.toHaveTextContent('break')

    await person.click(screen.getByLabelText('Break after period 2'))
    await waitFor(() => expect(preview).toHaveTextContent('break'))
  })

  it('puts the saved grid back when Discard changes is pressed', async () => {
    const person = userEvent.setup()
    open()

    await person.click(await screen.findByLabelText('Break after period 2'))
    const preview = screen.getByLabelText('Preview')
    await waitFor(() => expect(preview).toHaveTextContent('break'))

    await person.click(screen.getByRole('button', { name: 'Discard changes' }))
    await waitFor(() => expect(preview).not.toHaveTextContent('break'))
  })

  it('names the overlap and blocks Save when a period starts too early', async () => {
    const person = userEvent.setup()
    open()

    const start = await screen.findByLabelText('Period 3 starts')
    await person.clear(start)
    await person.type(start, '09:00')

    expect(await screen.findByText('Period 3 overlaps period 2.')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Save changes' })).toBeDisabled()
  })

  it('blocks Save when a period ends before it starts', async () => {
    const person = userEvent.setup()
    open()

    const end = await screen.findByLabelText('Period 1 ends')
    await person.clear(end)
    await person.type(end, '07:00')

    expect(await screen.findByText('The end time must be after the start time.')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Save changes' })).toBeDisabled()
  })

  it('refuses to leave the week without a single day', async () => {
    const person = userEvent.setup()
    open()

    // By role, because "Move Monday up" carries the day's name as well.
    await person.click(await screen.findByRole('checkbox', { name: /^Monday/ }))
    await person.click(screen.getByRole('checkbox', { name: /^Tuesday/ }))

    expect(await screen.findByText('Keep at least one day.')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Save changes' })).toBeDisabled()
  })

  it('asks before removing a period', async () => {
    const person = userEvent.setup()
    open()

    await person.click(await screen.findByRole('button', { name: 'Remove period 3' }))

    expect(await screen.findByText('Remove period 3?')).toBeInTheDocument()
    await person.click(screen.getByRole('button', { name: 'Remove period' }))

    await waitFor(() =>
      expect(screen.queryByLabelText('Period 3 starts')).not.toBeInTheDocument(),
    )
  })

  it('sends the days and the periods as whole lists', async () => {
    const person = userEvent.setup()
    const { calls } = open({
      'PUT /grid/days': { status: 200, body: GRID.days },
      'PUT /grid/periods': { status: 200, body: GRID.periods },
    })

    await person.click(await screen.findByLabelText('Break after period 2'))
    await person.click(screen.getByRole('button', { name: 'Save changes' }))

    await waitFor(() => {
      const days = calls.find((call) => call.path === '/grid/days')
      const periods = calls.find((call) => call.path === '/grid/periods')
      expect(days.body).toHaveLength(3)
      expect(periods.body).toHaveLength(3)
      expect(periods.body[1].break_after).toBe(true)
    })
  })

  it('lists what uses a period the server will not let go', async () => {
    const person = userEvent.setup()
    open({
      'PUT /grid/days': { status: 200, body: GRID.days },
      'PUT /grid/periods': {
        status: 409,
        body: { error: { code: 'in_use', message: 'Period 3 holds 12 placed cards.' } },
      },
    })

    await person.click(await screen.findByLabelText('Break after period 2'))
    await person.click(screen.getByRole('button', { name: 'Save changes' }))

    expect(await screen.findByText('Period 3 holds 12 placed cards.')).toBeInTheDocument()
  })

  it('moves a day up the list', async () => {
    const person = userEvent.setup()
    open()

    await person.click(await screen.findByRole('button', { name: 'Move Tuesday up' }))

    const boxes = screen.getAllByRole('checkbox')
    // The first day checkbox is now Tuesday's.
    expect(boxes[0]).toHaveAccessibleName(/Tuesday/)
  })
})
