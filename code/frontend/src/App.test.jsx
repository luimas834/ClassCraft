import { render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import App from './App.jsx'
import { installBackend, publicInfo } from './test/backend.js'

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
      'GET /public/info': { status: 200, body: publicInfo() },
      'GET /public/routine': {
        status: 404,
        body: {
          error: { code: 'no_published_routine', message: 'The routine has not been published yet.' },
        },
      },
    })

    render(<App />)

    expect(await screen.findByText('Computer Science and Engineering (CSE)')).toBeInTheDocument()
    expect(
      await screen.findByText(
        'The routine has not been published yet. Please check again later.',
      ),
    ).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Staff sign in' })).toBeInTheDocument()
  })
})
