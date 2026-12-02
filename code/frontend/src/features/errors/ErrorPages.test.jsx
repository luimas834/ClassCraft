import { screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { installBackend, someone } from '../../test/backend.js'
import { renderApp } from '../../test/renderApp.jsx'

afterEach(() => {
  vi.unstubAllGlobals()
})

const NOBODY = {
  status: 401,
  body: { error: { code: 'not_authenticated', message: 'Please sign in.' } },
}

describe('SCR-04 error pages', () => {
  it('shows Page not found for an address that does not exist', async () => {
    installBackend({ 'GET /auth/me': NOBODY })
    renderApp('/nothing-here')

    expect(await screen.findByRole('heading', { name: 'Page not found' })).toBeInTheDocument()
    expect(screen.getByText('The page you are looking for does not exist.')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Go to the routine' })).toHaveAttribute('href', '/')
  })

  it('offers the dashboard instead when someone is signed in', async () => {
    installBackend({ 'GET /auth/me': { status: 200, body: someone() } })
    renderApp('/nothing-here')

    expect(await screen.findByRole('link', { name: 'Go to the dashboard' })).toHaveAttribute(
      'href',
      '/app',
    )
  })
})
