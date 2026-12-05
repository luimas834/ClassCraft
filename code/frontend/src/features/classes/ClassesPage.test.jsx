import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { installBackend, pageOf, someone } from '../../test/backend.js'
import { renderApp } from '../../test/renderApp.jsx'

afterEach(() => {
  vi.unstubAllGlobals()
})

const SPLIT_CLASS = {
  id: 7,
  code: 'T1',
  name: 'Test year 1',
  kind: 'regular',
  size: 60,
  sort_order: 1,
  lesson_count: 4,
  periods_per_week: 6,
  divisions: [
    {
      id: 3,
      name: null,
      sort_order: 1,
      groups: [
        { id: 11, name: 'A', size: 30 },
        { id: 12, name: 'B', size: 30 },
      ],
    },
  ],
}

function open(handlers = {}) {
  const calls = installBackend({
    'GET /auth/me': { status: 200, body: someone() },
    'GET /classes': { status: 200, body: pageOf([SPLIT_CLASS]) },
    ...handlers,
  })
  const view = renderApp('/app/data/classes')
  return { ...view, calls }
}

describe('SCR-13 Classes', () => {
  it('shows the divisions of a class as chips', async () => {
    open()

    expect(await screen.findByText('A | B')).toBeInTheDocument()
    expect(screen.getByText('Test year 1')).toBeInTheDocument()
    expect(screen.getByText('Regular')).toBeInTheDocument()
  })

  it('offers Edit, Time off and Delete on every row', async () => {
    open()

    expect(await screen.findByRole('button', { name: 'Edit' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Time off' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Delete' })).toBeInTheDocument()
  })

  it('keeps Save dead until the code, the name and the kind are given', async () => {
    const person = userEvent.setup()
    open()

    await person.click(await screen.findByRole('button', { name: 'Add class' }))
    const save = screen.getByRole('button', { name: 'Save' })
    expect(save).toBeDisabled()

    await person.type(screen.getByLabelText(/^Code/), 'T2')
    await person.type(screen.getByLabelText(/^Name/), 'Test year 2')
    expect(save).toBeDisabled()

    await person.click(screen.getByRole('radio', { name: 'Regular' }))
    await waitFor(() => expect(save).toBeEnabled())
  })

  it('says so when two groups of one class share a name', async () => {
    const person = userEvent.setup()
    open({ 'GET /classes/7': { status: 200, body: SPLIT_CLASS } })

    await person.click(await screen.findByRole('button', { name: 'Edit' }))

    const names = await screen.findAllByLabelText('Group name')
    await person.clear(names[1])
    await person.type(names[1], 'A')

    // Both chips are now wrong, so both of them say so.
    const said = await screen.findAllByText('Group names must be different inside one class.')
    expect(said).toHaveLength(2)
    expect(screen.getByRole('button', { name: 'Save' })).toBeDisabled()
  })

  it('blocks Save while a division has no group', async () => {
    const person = userEvent.setup()
    open()

    await person.click(await screen.findByRole('button', { name: 'Edit' }))

    // Both chips of the one division go, which leaves the division empty.
    await person.click(await screen.findByRole('button', { name: 'Remove group A' }))
    await person.click(screen.getByRole('button', { name: 'Remove group B' }))

    expect(await screen.findByText('A division needs at least one group.')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Save' })).toBeDisabled()
  })

  it('sends the whole class, with the ids of the groups it kept', async () => {
    const person = userEvent.setup()
    const { calls } = open({
      'PUT /classes/7': { status: 200, body: SPLIT_CLASS },
    })

    await person.click(await screen.findByRole('button', { name: 'Edit' }))
    await person.click(await screen.findByRole('button', { name: 'group' }))

    const names = await screen.findAllByLabelText('Group name')
    await person.type(names[2], 'C')
    await person.click(screen.getByRole('button', { name: 'Save' }))

    await waitFor(() => {
      const sent = calls.find((call) => call.method === 'PUT' && call.path === '/classes/7')
      expect(sent).toBeTruthy()
      expect(sent.body.divisions[0].groups).toEqual([
        { id: 11, name: 'A', size: 30 },
        { id: 12, name: 'B', size: 30 },
        { id: null, name: 'C', size: null },
      ])
    })
  })

  it('adds a second division with its own chips', async () => {
    const person = userEvent.setup()
    open()

    await person.click(await screen.findByRole('button', { name: 'Edit' }))
    await person.click(await screen.findByRole('button', { name: 'Add division' }))

    expect(screen.getByText('Division 2')).toBeInTheDocument()
    // The new division starts with one empty chip, which is not a name yet.
    expect(screen.getByRole('button', { name: 'Save' })).toBeDisabled()
  })

  it('tells the committee how many lessons block a delete', async () => {
    const person = userEvent.setup()
    open({
      'DELETE /classes/7': {
        status: 409,
        body: { error: { code: 'in_use', message: 'T1 has 4 lessons.' } },
      },
    })

    await person.click(await screen.findByRole('button', { name: 'Delete' }))
    expect(await screen.findByText('Delete class T1?')).toBeInTheDocument()

    await person.click(screen.getByRole('button', { name: 'Delete class' }))
    expect(await screen.findByText('T1 has 4 lessons.')).toBeInTheDocument()
  })

  it('shows the empty state with both of its buttons', async () => {
    open({ 'GET /classes': { status: 200, body: pageOf([]) } })

    expect(await screen.findByText('No classes yet.')).toBeInTheDocument()
    const empty = screen.getByText('No classes yet.').closest('div')
    expect(within(empty).getByRole('button', { name: 'Add class' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Import data' })).toBeInTheDocument()
  })
})
