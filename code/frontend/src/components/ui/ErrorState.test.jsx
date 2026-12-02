import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'

import ErrorState from './ErrorState.jsx'

describe('ErrorState', () => {
  it('names what failed and offers one more go', async () => {
    const onRetry = vi.fn()
    render(<ErrorState message="Could not load teachers." onRetry={onRetry} />)

    expect(screen.getByText('Could not load teachers.')).toBeInTheDocument()

    await userEvent.click(screen.getByRole('button', { name: 'Try again' }))

    expect(onRetry).toHaveBeenCalledTimes(1)
  })
})
