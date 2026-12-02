import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { emptyPage, installBackend, pageOf, someone } from '../../test/backend.js'
import { renderApp } from '../../test/renderApp.jsx'

afterEach(() => {
  vi.unstubAllGlobals()
})

const GROUPS = [
  { id: 1, name: 'CSE classrooms', kind: 'classroom', room_count: 9 },
  { id: 2, name: 'CSE labs', kind: 'lab', room_count: 6 },
]

const LAB = {
  id: 10,
  name: 'L-1',
  kind: 'lab',
  room_group_id: 2,
  capacity: 30,
  is_active: true,
  lesson_count: 0,
}

const FIXED = {
  id: 11,
  name: 'L-Phy',
  kind: 'lab',
  room_group_id: null,
  capacity: 40,
  is_active: true,
  lesson_count: 0,
}

function open(handlers = {}) {
  const calls = installBackend({
    'GET /auth/me': { status: 200, body: someone() },
    'GET /room-groups': { status: 200, body: GROUPS },
    'GET /rooms': { status: 200, body: pageOf([LAB, FIXED]) },
    ...handlers,
  })
  const view = renderApp('/app/data/rooms')
  return { ...view, calls }
}

describe('SCR-12 Rooms', () => {
  it('shows the groups card with the help line and the room counts', async () => {
    open()

    expect(await screen.findByRole('heading', { name: 'Room groups' })).toBeInTheDocument()
    expect(
      screen.getByText(
        'Rooms in one group are interchangeable: a lesson may be put in any of them.',
      ),
    ).toBeInTheDocument()
    // The groups arrive in their own request, a moment after the heading.
    expect(await screen.findByRole('button', { name: 'Edit CSE labs' })).toBeInTheDocument()
    expect(screen.getByText('6 rooms')).toBeInTheDocument()
    expect(screen.getByText('9 rooms')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Add room group' })).toBeInTheDocument()
  })

  it('says Fixed room for a room that belongs to no group', async () => {
    open()

    await screen.findByText('L-1')
    const row = screen.getByText('L-Phy').closest('tr')
    expect(within(row).getByText('Fixed room')).toBeInTheDocument()
    // The other room shows its group's name instead.
    expect(within(screen.getByText('L-1').closest('tr')).getByText('CSE labs')).toBeInTheDocument()
  })

  it('offers only the groups of the type that was chosen', async () => {
    open()

    await userEvent.click(await screen.findByRole('button', { name: 'Add room' }))
    const dialog = within(await screen.findByRole('dialog'))

    await userEvent.selectOptions(dialog.getByLabelText(/Type/), 'lab')

    const group = dialog.getByLabelText('Room group')
    expect(within(group).getByRole('option', { name: 'CSE labs' })).toBeInTheDocument()
    expect(within(group).queryByRole('option', { name: 'CSE classrooms' })).not.toBeInTheDocument()
    expect(within(group).getByRole('option', { name: 'None — fixed room' })).toBeInTheDocument()
  })

  it('empties a group that the new type no longer fits', async () => {
    open()

    await userEvent.click(await screen.findByRole('button', { name: 'Add room' }))
    const dialog = within(await screen.findByRole('dialog'))

    await userEvent.selectOptions(dialog.getByLabelText(/Type/), 'lab')
    await userEvent.selectOptions(dialog.getByLabelText('Room group'), '2')
    expect(dialog.getByLabelText('Room group')).toHaveValue('2')

    await userEvent.selectOptions(dialog.getByLabelText(/Type/), 'classroom')

    await waitFor(() => {
      expect(dialog.getByLabelText('Room group')).toHaveValue('')
    })
  })

  it('keeps Save dead until a name and a type are given', async () => {
    open()

    await userEvent.click(await screen.findByRole('button', { name: 'Add room' }))
    const dialog = within(await screen.findByRole('dialog'))
    const save = dialog.getByRole('button', { name: 'Save' })
    expect(save).toBeDisabled()

    await userEvent.type(dialog.getByRole('textbox', { name: /Name/ }), 'L-2')
    await userEvent.selectOptions(dialog.getByLabelText(/Type/), 'lab')

    await waitFor(() => expect(save).toBeEnabled())
  })

  it('says a group still has rooms when the server refuses to remove it', async () => {
    open({
      'DELETE /room-groups/2': {
        status: 409,
        body: {
          error: { code: 'in_use', message: 'CSE labs still has 6 rooms and 0 lessons.' },
        },
      },
    })

    await userEvent.click(await screen.findByRole('button', { name: 'Edit CSE labs' }))
    await userEvent.click(await screen.findByRole('button', { name: 'Delete group' }))
    expect(await screen.findByText('Delete room group CSE labs?')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Delete group' }))

    expect(
      await screen.findByText('CSE labs still has 6 rooms and 0 lessons.'),
    ).toBeInTheDocument()
  })

  it('offers both buttons when there are no rooms at all', async () => {
    open({ 'GET /rooms': { status: 200, body: emptyPage() } })

    expect(await screen.findByText('No rooms yet.')).toBeInTheDocument()
    expect(screen.getAllByRole('button', { name: 'Add room' })).toHaveLength(2)
    expect(screen.getByRole('button', { name: 'Import data' })).toBeInTheDocument()
  })
})
