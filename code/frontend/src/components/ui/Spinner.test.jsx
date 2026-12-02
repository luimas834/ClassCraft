import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import Spinner from './Spinner.jsx'

describe('Spinner', () => {
  it('tells a screen reader that something is loading', () => {
    render(<Spinner />)

    expect(screen.getByRole('status', { name: 'Loading' })).toBeInTheDocument()
  })
})
