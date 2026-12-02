import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'

import Dialog from './Dialog.jsx'

describe('Dialog', () => {
  it('shows its title and body while it is open', () => {
    render(
      <Dialog open onClose={() => {}} title="Add teacher">
        <p>The form goes here.</p>
      </Dialog>,
    )

    expect(screen.getByRole('dialog')).toBeInTheDocument()
    expect(screen.getByText('Add teacher')).toBeInTheDocument()
    expect(screen.getByText('The form goes here.')).toBeInTheDocument()
  })

  it('shows nothing while it is closed', () => {
    render(
      <Dialog open={false} onClose={() => {}} title="Add teacher">
        <p>The form goes here.</p>
      </Dialog>,
    )

    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  })

  it('closes when Esc is pressed', async () => {
    const onClose = vi.fn()
    render(
      <Dialog open onClose={onClose} title="Add teacher">
        <p>The form goes here.</p>
      </Dialog>,
    )

    await userEvent.keyboard('{Escape}')

    expect(onClose).toHaveBeenCalled()
  })

  it('closes from the close button', async () => {
    const onClose = vi.fn()
    render(
      <Dialog open onClose={onClose} title="Add teacher">
        <p>The form goes here.</p>
      </Dialog>,
    )

    await userEvent.click(screen.getByRole('button', { name: 'Close' }))

    expect(onClose).toHaveBeenCalled()
  })
})
