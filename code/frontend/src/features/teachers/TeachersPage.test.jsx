import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { emptyPage, installBackend, pageOf, someone } from '../../test/backend.js'
import { renderApp } from '../../test/renderApp.jsx'

afterEach(() => {
  vi.unstubAllGlobals()
})

const AJWAD = {
  id: 1,
  code: 'AA',
  name: 'Ajwad Abrar',
  tag: null,
  is_external: false,
  is_placeholder: false,
  email: null,
  is_active: true,
  availability_submitted_at: null,
  lesson_count: 6,
  periods_per_week: 14,
  has_account: false,
}

function open(handlers = {}) {
  const calls = installBackend({
    'GET /auth/me': { status: 200, body: someone() },
    'GET /teachers': { status: 200, body: pageOf([AJWAD]) },
    ...handlers,
  })
  const view = renderApp('/app/data/teachers')
  return { ...view, calls }
}

describe('SCR-11 Teachers', () => {
  it('shows the rows, the count and the teacher facts', async () => {
    open()

    expect(await screen.findByRole('heading', { name: 'Teachers (1)' })).toBeInTheDocument()
    expect(screen.getByText('Ajwad Abrar')).toBeInTheDocument()
    expect(screen.getByText('6 lessons · 14 periods')).toBeInTheDocument()
    // No account yet, so the link to SCR-27 is offered instead.
    expect(screen.getByRole('link', { name: 'Create account' })).toBeInTheDocument()
  })

  it('offers both buttons when there are no teachers at all', async () => {
    open({ 'GET /teachers': { status: 200, body: emptyPage() } })

    expect(await screen.findByText('No teachers yet.')).toBeInTheDocument()
    // One in the page header, one in the empty state.
    expect(screen.getAllByRole('button', { name: 'Add teacher' })).toHaveLength(2)
    expect(screen.getByRole('button', { name: 'Import data' })).toBeInTheDocument()
  })

  it('keeps Save dead until the code and the name are right', async () => {
    open()

    await userEvent.click(await screen.findByRole('button', { name: 'Add teacher' }))

    const dialog = within(await screen.findByRole('dialog'))
    const save = dialog.getByRole('button', { name: 'Save' })
    expect(save).toBeDisabled()

    await userEvent.type(dialog.getByRole('textbox', { name: /Code/ }), 'AA')
    expect(save).toBeDisabled()

    await userEvent.type(dialog.getByRole('textbox', { name: /Name/ }), 'Ajwad Abrar')
    await waitFor(() => expect(save).toBeEnabled())
  })

  it('refuses a code that is already used, under the Code box', async () => {
    open({
      'POST /teachers': {
        status: 409,
        body: { error: { code: 'conflict', message: 'This code is already used.' } },
      },
    })

    await userEvent.click(await screen.findByRole('button', { name: 'Add teacher' }))
    const dialog = within(await screen.findByRole('dialog'))
    await userEvent.type(dialog.getByRole('textbox', { name: /Code/ }), 'AA')
    await userEvent.type(dialog.getByRole('textbox', { name: /Name/ }), 'Ajwad Abrar')
    await userEvent.click(dialog.getByRole('button', { name: 'Save' }))

    expect(await screen.findByText('This code is already used.')).toBeInTheDocument()
  })

  it('saves the code in upper case, as the API stores it', async () => {
    const { calls } = open({ 'POST /teachers': { status: 201, body: AJWAD } })

    await userEvent.click(await screen.findByRole('button', { name: 'Add teacher' }))
    const dialog = within(await screen.findByRole('dialog'))
    await userEvent.type(dialog.getByRole('textbox', { name: /Code/ }), 'aa')
    await userEvent.type(dialog.getByRole('textbox', { name: /Name/ }), 'Ajwad Abrar')
    await userEvent.click(dialog.getByRole('button', { name: 'Save' }))

    await waitFor(() => {
      const sent = calls.find((call) => call.method === 'POST' && call.path === '/teachers')
      expect(sent.body.code).toBe('AA')
    })
  })

  it('deletes only after the red button, never from opening the question', async () => {
    const { calls } = open({ 'DELETE /teachers/1': { status: 204, body: null } })

    await userEvent.click(await screen.findByRole('button', { name: 'Delete' }))
    expect(await screen.findByText('Delete teacher AA?')).toBeInTheDocument()
    expect(calls.some((call) => call.method === 'DELETE')).toBe(false)

    await userEvent.click(screen.getByRole('button', { name: 'Delete teacher' }))

    await waitFor(() => {
      expect(calls.some((call) => call.method === 'DELETE' && call.path === '/teachers/1')).toBe(
        true,
      )
    })
  })

  it('offers Deactivate instead when lessons still use the teacher', async () => {
    open({
      'DELETE /teachers/1': {
        status: 409,
        body: {
          error: {
            code: 'in_use',
            message:
              'AA teaches 6 lessons. Remove them from the lessons or deactivate the teacher.',
          },
        },
      },
    })

    await userEvent.click(await screen.findByRole('button', { name: 'Delete' }))
    await userEvent.click(screen.getByRole('button', { name: 'Delete teacher' }))

    expect(
      await screen.findByText(
        'AA teaches 6 lessons. Remove them from the lessons or deactivate the teacher.',
      ),
    ).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Deactivate instead' })).toBeInTheDocument()
  })

  it('puts the typed search in the address after the delay', async () => {
    const { calls, place } = open()

    await screen.findByText('Ajwad Abrar')
    await userEvent.type(screen.getByRole('searchbox', { name: 'Search teachers' }), 'ajw')

    await waitFor(() => {
      expect(place.search).toContain('search=ajw')
    })
    await waitFor(() => {
      expect(calls.some((call) => call.query.search === 'ajw')).toBe(true)
    })
  })

  it('sorts by a column title and says so in the address', async () => {
    const { place } = open()

    await userEvent.click(await screen.findByRole('button', { name: /^Name/ }))

    await waitFor(() => {
      expect(place.search).toContain('sort=name')
    })
  })

  it('says when the list could not be loaded', async () => {
    open({
      'GET /teachers': {
        status: 500,
        body: { error: { code: 'server_error', message: 'Something went wrong.' } },
      },
    })

    // A 500 is tried once more before the screen gives up, so this waits
    // longer than the usual second.
    expect(
      await screen.findByText('Could not load teachers.', undefined, { timeout: 5000 }),
    ).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Try again' })).toBeInTheDocument()
  })
})
