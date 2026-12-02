import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { emptyPage, installBackend, pageOf, someone } from '../../test/backend.js'
import { renderApp } from '../../test/renderApp.jsx'

afterEach(() => {
  vi.unstubAllGlobals()
})

const ALGORITHMS = {
  id: 3,
  code: 'CSE 4105',
  title: 'Algorithms',
  kind: 'theory',
  colour: null,
  lesson_count: 4,
}

function open(handlers = {}) {
  const calls = installBackend({
    'GET /auth/me': { status: 200, body: someone() },
    'GET /courses': { status: 200, body: pageOf([ALGORITHMS]) },
    ...handlers,
  })
  const view = renderApp('/app/data/courses')
  return { ...view, calls }
}

describe('SCR-14 Courses', () => {
  it('shows the courses with their kind', async () => {
    open()

    expect(await screen.findByRole('heading', { name: 'Courses (1)' })).toBeInTheDocument()
    expect(screen.getByText('CSE 4105')).toBeInTheDocument()
    expect(screen.getByText('Algorithms')).toBeInTheDocument()
    expect(screen.getByText('Theory')).toBeInTheDocument()
  })

  it('keeps Save dead until the code and the kind are given', async () => {
    open()

    await userEvent.click(await screen.findByRole('button', { name: 'Add course' }))
    const dialog = within(await screen.findByRole('dialog'))
    const save = dialog.getByRole('button', { name: 'Save' })
    expect(save).toBeDisabled()

    await userEvent.type(dialog.getByRole('textbox', { name: /Code/ }), 'CSE 4108')
    expect(save).toBeDisabled()

    await userEvent.selectOptions(dialog.getByLabelText(/Kind/), 'lab')
    await waitFor(() => expect(save).toBeEnabled())
  })

  it('starts on Automatic and sends no colour when it is left there', async () => {
    const { calls } = open({ 'POST /courses': { status: 201, body: ALGORITHMS } })

    await userEvent.click(await screen.findByRole('button', { name: 'Add course' }))
    const dialog = within(await screen.findByRole('dialog'))
    expect(dialog.getByRole('button', { name: /Automatic/ })).toHaveAttribute(
      'aria-pressed',
      'true',
    )

    await userEvent.type(dialog.getByRole('textbox', { name: /Code/ }), 'CSE 4108')
    await userEvent.selectOptions(dialog.getByLabelText(/Kind/), 'lab')
    await userEvent.click(dialog.getByRole('button', { name: 'Save' }))

    await waitFor(() => {
      const sent = calls.find((call) => call.method === 'POST' && call.path === '/courses')
      expect(sent.body.colour).toBeNull()
    })
  })

  it('sends the swatch that was chosen', async () => {
    const { calls } = open({ 'POST /courses': { status: 201, body: ALGORITHMS } })

    await userEvent.click(await screen.findByRole('button', { name: 'Add course' }))
    const dialog = within(await screen.findByRole('dialog'))
    await userEvent.type(dialog.getByRole('textbox', { name: /Code/ }), 'CSE 4108')
    await userEvent.selectOptions(dialog.getByLabelText(/Kind/), 'lab')
    await userEvent.click(dialog.getByRole('button', { name: 'Colour 7' }))
    await userEvent.click(dialog.getByRole('button', { name: 'Save' }))

    await waitFor(() => {
      const sent = calls.find((call) => call.method === 'POST' && call.path === '/courses')
      expect(sent.body.colour).toBe(7)
    })
  })

  it('says how many lessons use a course that cannot be removed', async () => {
    open({
      'DELETE /courses/3': {
        status: 409,
        body: { error: { code: 'in_use', message: 'CSE 4105 has 4 lessons.' } },
      },
    })

    await userEvent.click(await screen.findByRole('button', { name: 'Delete' }))
    expect(await screen.findByText('Delete course CSE 4105?')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Delete course' }))

    expect(await screen.findByText('CSE 4105 has 4 lessons.')).toBeInTheDocument()
  })

  it('offers both buttons when there are no courses at all', async () => {
    open({ 'GET /courses': { status: 200, body: emptyPage() } })

    expect(await screen.findByText('No courses yet.')).toBeInTheDocument()
    expect(screen.getAllByRole('button', { name: 'Add course' })).toHaveLength(2)
    expect(screen.getByRole('button', { name: 'Import data' })).toBeInTheDocument()
  })
})
