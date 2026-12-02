import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import App from './App.jsx'

describe('App', () => {
  it('opens on the public page, with the department header', async () => {
    render(<App />)

    expect(await screen.findByText('Computer Science and Engineering (CSE)')).toBeInTheDocument()
    expect(screen.getByText('Coming soon: SCR-01 Public routine')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Staff sign in' })).toBeInTheDocument()
  })
})
