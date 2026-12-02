import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { installBackend, someone } from '../../test/backend.js'
import { renderApp } from '../../test/renderApp.jsx'

afterEach(() => {
  vi.unstubAllGlobals()
})

async function openPage({ forced = false, onChange } = {}) {
  const calls = installBackend({
    'GET /auth/me': { status: 200, body: someone({ must_change_password: forced }) },
    'POST /auth/change-password': onChange ?? { status: 204, body: null },
  })
  const view = renderApp('/account/password')
  await screen.findByRole('heading', { name: 'Change password' })
  return { ...view, calls }
}

async function fill({ current = 'temporary1', next = 'a-long-password', repeat }) {
  await userEvent.type(screen.getByLabelText('Current password'), current)
  await userEvent.type(screen.getByLabelText(/New password/), next)
  await userEvent.type(screen.getByLabelText('Repeat new password'), repeat ?? next)
}

describe('SCR-03 Change password', () => {
  it('says why the page opened when the change is forced', async () => {
    await openPage({ forced: true })

    expect(
      screen.getByText('You are using a temporary password. Choose your own to continue.'),
    ).toBeInTheDocument()
    // There is nothing to go back to, so Cancel is not offered.
    expect(screen.queryByRole('button', { name: 'Cancel' })).not.toBeInTheDocument()

    // The only way out is Sign out, inside the user menu.
    await userEvent.click(screen.getByRole('button', { name: /Routine Committee/ }))
    expect(await screen.findByRole('menuitem', { name: 'Sign out' })).toBeInTheDocument()
    // Changing the password is what this page is for, so the menu does not
    // offer it again.
    expect(screen.queryByRole('menuitem', { name: 'Change password' })).not.toBeInTheDocument()
  })

  it('offers Cancel when the change was chosen', async () => {
    await openPage({ forced: false })

    expect(screen.queryByText(/temporary password/)).not.toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Cancel' })).toBeInTheDocument()
  })

  it('cannot be sent until all three boxes are right', async () => {
    await openPage({ forced: true })

    expect(screen.getByRole('button', { name: 'Change password' })).toBeDisabled()

    await fill({})

    await waitFor(() => {
      expect(screen.getByRole('button', { name: 'Change password' })).toBeEnabled()
    })
  })

  it('asks for the current password', async () => {
    await openPage({ forced: true })

    await userEvent.click(screen.getByLabelText('Current password'))
    await userEvent.tab()

    expect(await screen.findByText('Enter your current password.')).toBeInTheDocument()
  })

  it('wants at least ten characters', async () => {
    await openPage({ forced: true })

    await userEvent.type(screen.getByLabelText(/New password/), 'short')
    await userEvent.tab()

    expect(await screen.findByText('Use at least 10 characters.')).toBeInTheDocument()
  })

  it('wants the two new passwords to match', async () => {
    await openPage({ forced: true })

    await fill({ next: 'a-long-password', repeat: 'a-different-one' })
    await userEvent.tab()

    expect(await screen.findByText('The two passwords do not match.')).toBeInTheDocument()
  })

  it('shows the server message under the field it belongs to', async () => {
    await openPage({
      forced: true,
      onChange: {
        status: 422,
        body: {
          error: {
            code: 'validation_error',
            message: 'Please fix the marked fields.',
            fields: { current_password: 'The current password is wrong.' },
          },
        },
      },
    })

    await fill({})
    await userEvent.click(screen.getByRole('button', { name: 'Change password' }))

    expect(await screen.findByText('The current password is wrong.')).toBeInTheDocument()
  })

  it('refuses a password that was used before, as the server says', async () => {
    await openPage({
      forced: true,
      onChange: {
        status: 422,
        body: {
          error: {
            code: 'validation_error',
            message: 'Please fix the marked fields.',
            fields: { new_password: 'Choose a password you have not used here before.' },
          },
        },
      },
    })

    await fill({})
    await userEvent.click(screen.getByRole('button', { name: 'Change password' }))

    expect(
      await screen.findByText('Choose a password you have not used here before.'),
    ).toBeInTheDocument()
  })

  it('sends the two passwords in the shape the API asks for', async () => {
    const { calls } = await openPage({ forced: true })

    await fill({ current: 'temporary1', next: 'a-long-password' })
    await userEvent.click(screen.getByRole('button', { name: 'Change password' }))

    await waitFor(() => {
      const sent = calls.find((call) => call.path === '/auth/change-password')
      expect(sent.body).toEqual({
        current_password: 'temporary1',
        new_password: 'a-long-password',
      })
    })
  })
})
