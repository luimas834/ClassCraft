import { screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { emptyDashboard, installBackend, someone } from '../test/backend.js'
import { renderApp } from '../test/renderApp.jsx'

afterEach(() => {
  vi.unstubAllGlobals()
})

const NOBODY = {
  status: 401,
  body: { error: { code: 'not_authenticated', message: 'Please sign in.' } },
}

describe('the page guard', () => {
  it('sends a visitor to the sign-in page and remembers where they were going', async () => {
    installBackend({ 'GET /auth/me': NOBODY })
    const { place } = renderApp('/app/data/teachers')

    await waitFor(() => {
      expect(place.pathname).toBe('/login')
    })
    expect(await screen.findByRole('heading', { name: 'Sign in for staff' })).toBeInTheDocument()
  })

  it('sends a temporary password to the change-password page instead of the dashboard', async () => {
    installBackend({
      'GET /auth/me': { status: 200, body: someone({ must_change_password: true }) },
    })
    const { place } = renderApp('/app')

    await waitFor(() => {
      expect(place.pathname).toBe('/account/password')
    })
    expect(
      await screen.findByText('You are using a temporary password. Choose your own to continue.'),
    ).toBeInTheDocument()
  })

  it('shows a teacher No access on a committee page', async () => {
    installBackend({
      'GET /auth/me': { status: 200, body: someone({ role: 'teacher', teacher_id: 3 }) },
    })
    renderApp('/app')

    expect(
      await screen.findByRole('heading', { name: 'You do not have access to this page' }),
    ).toBeInTheDocument()
    expect(screen.getByText('This page is for the routine committee.')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Go to my page' })).toHaveAttribute('href', '/teacher')
  })

  it('shows a committee member No access on a teacher page', async () => {
    installBackend({ 'GET /auth/me': { status: 200, body: someone() } })
    renderApp('/teacher')

    expect(
      await screen.findByRole('heading', { name: 'You do not have access to this page' }),
    ).toBeInTheDocument()
    expect(screen.getByText('This page is for teachers.')).toBeInTheDocument()
  })

  it('lets a committee member into the dashboard', async () => {
    installBackend({
      'GET /auth/me': { status: 200, body: someone() },
      'GET /dashboard': { status: 200, body: emptyDashboard() },
      'GET /jobs/active': { status: 200, body: null },
    })
    renderApp('/app')

    expect(
      await screen.findByText('Welcome to ClassCraft. Start by bringing in your data.'),
    ).toBeInTheDocument()
  })

  it('lets a teacher into their own pages', async () => {
    installBackend({
      'GET /auth/me': { status: 200, body: someone({ role: 'teacher', teacher_id: 3 }) },
    })
    renderApp('/teacher')

    expect(await screen.findByText('Coming soon: SCR-30 My routine')).toBeInTheDocument()
  })
})
