import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { installBackend, someone } from '../../test/backend.js'
import { renderApp } from '../../test/renderApp.jsx'

afterEach(() => {
  vi.unstubAllGlobals()
})

const NOBODY = { status: 401, body: { error: { code: 'not_authenticated', message: 'Please sign in.' } } }

describe('SCR-02 Sign in', () => {
  it('cannot be sent while a box is empty', async () => {
    installBackend({ 'GET /auth/me': NOBODY })
    renderApp('/login')

    const button = await screen.findByRole('button', { name: 'Sign in' })
    expect(button).toBeDisabled()

    await userEvent.type(screen.getByLabelText('Email'), 'teacher@example.test')
    expect(button).toBeDisabled()

    await userEvent.type(screen.getByLabelText('Password'), 'a-long-password')
    expect(button).toBeEnabled()
  })

  it('shows the server sentence when the password is wrong', async () => {
    installBackend({
      'GET /auth/me': NOBODY,
      'POST /auth/login': {
        status: 401,
        body: { error: { code: 'invalid_credentials', message: 'Email or password is wrong.' } },
      },
    })
    renderApp('/login')

    await userEvent.type(await screen.findByLabelText('Email'), 'someone@example.test')
    await userEvent.type(screen.getByLabelText('Password'), 'wrong-password')
    await userEvent.click(screen.getByRole('button', { name: 'Sign in' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('Email or password is wrong.')
  })

  it('says when an account has been switched off', async () => {
    installBackend({
      'GET /auth/me': NOBODY,
      'POST /auth/login': {
        status: 403,
        body: {
          error: {
            code: 'account_disabled',
            message: 'This account has been deactivated. Contact the routine committee.',
          },
        },
      },
    })
    renderApp('/login')

    await userEvent.type(await screen.findByLabelText('Email'), 'old@example.test')
    await userEvent.type(screen.getByLabelText('Password'), 'a-long-password')
    await userEvent.click(screen.getByRole('button', { name: 'Sign in' }))

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'This account has been deactivated. Contact the routine committee.',
    )
  })

  it('complains about an address that is not one', async () => {
    installBackend({ 'GET /auth/me': NOBODY })
    renderApp('/login')

    await userEvent.type(await screen.findByLabelText('Email'), 'not-an-address')
    await userEvent.type(screen.getByLabelText('Password'), 'a-long-password')
    await userEvent.click(screen.getByRole('button', { name: 'Sign in' }))

    expect(
      await screen.findByText('This does not look like an email address.'),
    ).toBeInTheDocument()
  })

  it('takes a committee member to the dashboard', async () => {
    installBackend({
      'GET /auth/me': NOBODY,
      'POST /auth/login': { status: 200, body: someone() },
    })
    const { place } = renderApp('/login')

    await userEvent.type(await screen.findByLabelText('Email'), 'committee@example.test')
    await userEvent.type(screen.getByLabelText('Password'), 'a-long-password')
    await userEvent.click(screen.getByRole('button', { name: 'Sign in' }))

    await waitFor(() => {
      expect(place.pathname).toBe('/app')
    })
  })

  it('takes a temporary password straight to the change-password page', async () => {
    installBackend({
      'GET /auth/me': NOBODY,
      'POST /auth/login': { status: 200, body: someone({ must_change_password: true }) },
    })
    const { place } = renderApp('/login')

    await userEvent.type(await screen.findByLabelText('Email'), 'committee@example.test')
    await userEvent.type(screen.getByLabelText('Password'), 'temporary1')
    await userEvent.click(screen.getByRole('button', { name: 'Sign in' }))

    await waitFor(() => {
      expect(place.pathname).toBe('/account/password')
    })
  })

  it('offers the way back to the public routine', async () => {
    installBackend({ 'GET /auth/me': NOBODY })
    renderApp('/login')

    expect(await screen.findByRole('link', { name: '‹ Back to the routine' })).toHaveAttribute(
      'href',
      '/',
    )
  })
})
