import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Pencil } from 'lucide-react'
import { describe, expect, it, vi } from 'vitest'

import IconButton from './IconButton.jsx'

describe('IconButton', () => {
  it('carries its label for a screen reader', () => {
    render(<IconButton icon={Pencil} label="Edit" />)

    expect(screen.getByRole('button', { name: 'Edit' })).toBeInTheDocument()
  })

  it('shows the same words as a tooltip when the pointer rests on it', async () => {
    render(<IconButton icon={Pencil} label="Edit" />)

    await userEvent.hover(screen.getByRole('button', { name: 'Edit' }))

    expect(screen.getByRole('tooltip')).toHaveTextContent('Edit')
  })

  it('tells the screen when it is pressed', async () => {
    const onClick = vi.fn()
    render(<IconButton icon={Pencil} label="Edit" onClick={onClick} />)

    await userEvent.click(screen.getByRole('button', { name: 'Edit' }))

    expect(onClick).toHaveBeenCalledTimes(1)
  })
})
