import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { installBackend, someone } from '../../test/backend.js'
import { renderApp } from '../../test/renderApp.jsx'

afterEach(() => {
  vi.unstubAllGlobals()
})

const RULES = {
  core: [
    { code: 'H1', title: 'Every lesson is placed', description: 'Each card gets one slot.' },
    { code: 'H3', title: 'A teacher takes one lesson at a time', description: 'Never two.' },
  ],
  switches: [
    {
      code: 'H8',
      title: 'Teachers teach only when they are available',
      description: 'Only in a free period.',
      enabled: true,
    },
    {
      code: 'H9',
      title: 'The same course is not held twice on one day for a class',
      description: 'On different days.',
      enabled: true,
    },
    {
      code: 'H12',
      title: 'The room is big enough for the class',
      description: 'Seats its students.',
      enabled: false,
    },
  ],
  preferences: [],
  specific: [
    {
      type: 'fixed_card',
      label: 'A lesson is fixed on Monday, period 1',
      detail: 'Decided outside the department.',
      route: '/app/data/lessons?lesson=4',
    },
    {
      type: 'room_time_off',
      label: 'R-301 is reserved for 2 periods',
      detail: 'Seminar',
      route: '/app/data/time-off?room=9',
    },
  ],
}

const COUNTS = {
  counts: {
    teachers: 40,
    rooms: 31,
    classes: 27,
    courses: 50,
    lessons: 120,
    cards: 307,
    classes_without_size: 27,
    rooms_without_capacity: 31,
  },
}

function open(handlers = {}) {
  const calls = installBackend({
    'GET /auth/me': { status: 200, body: someone() },
    'GET /rules': { status: 200, body: RULES },
    'GET /dashboard': { status: 200, body: COUNTS },
    ...handlers,
  })
  const view = renderApp('/app/rules')
  return { ...view, calls }
}

const switchFor = (name) => screen.getByRole('switch', { name })

describe('SCR-19 Rules', () => {
  it('says that a change only affects the next generation', async () => {
    open()

    expect(
      await screen.findByText('Changes apply to the next generation. Existing routines do not change.'),
    ).toBeInTheDocument()
  })

  it('keeps the basic rules hidden until Show is clicked', async () => {
    open()

    expect(await screen.findByText('Basic rules — always on (2)')).toBeInTheDocument()
    // Reference material, not something to scroll past every visit.
    expect(screen.queryByText('Every lesson is placed')).not.toBeInTheDocument()

    await userEvent.click(screen.getByRole('button', { name: 'Show' }))

    expect(screen.getByText('Every lesson is placed')).toBeInTheDocument()
    expect(screen.getByText('A teacher takes one lesson at a time')).toBeInTheDocument()

    await userEvent.click(screen.getByRole('button', { name: 'Hide' }))

    expect(screen.queryByText('Every lesson is placed')).not.toBeInTheDocument()
  })

  it('shows each switch in the state the server reported', async () => {
    open()

    await screen.findByText('Rules you can switch')

    expect(switchFor('Teachers teach only when they are available')).toBeChecked()
    expect(switchFor('The room is big enough for the class')).not.toBeChecked()
  })

  it('saves a switch at once and shows a tick', async () => {
    const { calls } = open({
      'PATCH /rules/H9': { status: 200, body: { code: 'H9', enabled: false } },
    })

    await screen.findByText('Rules you can switch')
    await userEvent.click(
      switchFor('The same course is not held twice on one day for a class'),
    )

    expect(await screen.findByText('Saved')).toBeInTheDocument()

    const patch = calls.find((call) => call.method === 'PATCH' && call.path === '/rules/H9')
    expect(patch).toBeTruthy()
    expect(patch.body).toEqual({ enabled: false })
  })

  it('puts the switch back and says so when the save fails', async () => {
    open({
      'PATCH /rules/H9': {
        status: 500,
        body: { error: { code: 'server_error', message: 'Something went wrong.' } },
      },
    })

    await screen.findByText('Rules you can switch')
    const theSwitch = () =>
      switchFor('The same course is not held twice on one day for a class')
    expect(theSwitch()).toBeChecked()

    await userEvent.click(theSwitch())

    expect(await screen.findByText('Could not save the rule. Try again.')).toBeInTheDocument()
    // A switch left in the new position would be a lie about the next run.
    await waitFor(() => expect(theSwitch()).toBeChecked())
  })

  it('says how many sizes are missing under the room-size rule', async () => {
    open()

    expect(
      await screen.findByText('Sizes are missing for 27 classes and 31 rooms.'),
    ).toBeInTheDocument()
  })

  it('asks before putting the rules back to their defaults', async () => {
    const { calls } = open({
      'POST /rules/reset': { status: 200, body: RULES },
    })

    await screen.findByText('Rules you can switch')
    await userEvent.click(screen.getByRole('button', { name: 'Reset to defaults' }))

    const question = within(screen.getByRole('dialog'))
    expect(
      question.getByText('Put all rules and weights back to their defaults?'),
    ).toBeInTheDocument()

    // Nothing has been sent while the question is still open.
    expect(calls.some((call) => call.path === '/rules/reset')).toBe(false)

    await userEvent.click(question.getByRole('button', { name: 'Reset to defaults' }))

    await waitFor(() => {
      expect(calls.some((call) => call.method === 'POST' && call.path === '/rules/reset')).toBe(
        true,
      )
    })
  })

  it('lists the rules that came from the data, with a way to open each', async () => {
    open()

    expect(await screen.findByText('Specific rules (2)')).toBeInTheDocument()
    expect(screen.getByText('A lesson is fixed on Monday, period 1')).toBeInTheDocument()
    expect(screen.getByText('R-301 is reserved for 2 periods')).toBeInTheDocument()

    const links = screen.getAllByRole('link', { name: 'Open' })
    expect(links).toHaveLength(2)
    expect(links[0]).toHaveAttribute('href', '/app/data/lessons?lesson=4')
    expect(links[1]).toHaveAttribute('href', '/app/data/time-off?room=9')
  })

  it('says so when there are no specific rules', async () => {
    open({ 'GET /rules': { status: 200, body: { ...RULES, specific: [] } } })

    expect(await screen.findByText('No specific rules.')).toBeInTheDocument()
    expect(
      screen.getByText('Use Add rule to fix a lesson to a slot or reserve a room.'),
    ).toBeInTheDocument()
  })

  it('says so when the rules cannot be loaded', async () => {
    open({ 'GET /rules': { status: 500, body: null } })

    expect(await screen.findByText('Could not load the rules.')).toBeInTheDocument()
  })
})
