import { render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import App from './App.jsx'
import { installBackend } from './test/backend.js'

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('App', () => {
  it('opens on the public page, with the department header', async () => {
    // Nobody is signed in, which is what a visitor's first request answers.
    installBackend({
      'GET /auth/me': {
        status: 401,
        body: { error: { code: 'not_authenticated', message: 'Please sign in.' } },
      },
    })

    render(<App />)

    expect(await screen.findByText('Computer Science and Engineering (CSE)')).toBeInTheDocument()
    expect(screen.getByText('Coming soon: SCR-01 Public routine')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Staff sign in' })).toBeInTheDocument()
  })
})
