import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'

import Input from './Input.jsx'

describe('Input', () => {
  it('ties its label to the box and marks a required field', () => {
    render(<Input id="code" label="Code" required />)

    expect(screen.getByLabelText(/Code/)).toBeRequired()
  })

  it('shows the hint when there is no error', () => {
    render(<Input id="tag" label="Tag" hint="Up to 10 characters." />)

    expect(screen.getByText('Up to 10 characters.')).toBeInTheDocument()
  })

  it('shows the error message instead of the hint', () => {
    render(
      <Input id="code" label="Code" hint="Up to 8 characters." error="This code is already used." />,
    )

    expect(screen.getByText('This code is already used.')).toBeInTheDocument()
    expect(screen.queryByText('Up to 8 characters.')).not.toBeInTheDocument()
    expect(screen.getByLabelText(/Code/)).toHaveAttribute('aria-invalid', 'true')
  })

  it('can show and hide a password', async () => {
    render(<Input id="password" label="Password" type="password" />)

    expect(screen.getByLabelText('Password')).toHaveAttribute('type', 'password')

    await userEvent.click(screen.getByRole('button', { name: 'Show password' }))

    expect(screen.getByLabelText('Password')).toHaveAttribute('type', 'text')
  })
})
