import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'

import ConfirmDialog from './ConfirmDialog.jsx'

function open(props = {}) {
  const onConfirm = vi.fn()
  const onClose = vi.fn()
  render(
    <ConfirmDialog
      open
      onClose={onClose}
      onConfirm={onConfirm}
      title="Delete teacher AA?"
      body="This cannot be undone."
      confirmLabel="Delete teacher"
      {...props}
    />,
  )
  return { onConfirm, onClose }
}

describe('ConfirmDialog', () => {
  it('asks the question and says what happens', () => {
    open()

    expect(screen.getByText('Delete teacher AA?')).toBeInTheDocument()
    expect(screen.getByText('This cannot be undone.')).toBeInTheDocument()
  })

  it('deletes only when the red button is clicked', async () => {
    const { onConfirm } = open()

    await userEvent.click(screen.getByRole('button', { name: 'Delete teacher' }))

    expect(onConfirm).toHaveBeenCalledTimes(1)
  })

  it('does not delete when Cancel is clicked', async () => {
    const { onConfirm, onClose } = open()

    await userEvent.click(screen.getByRole('button', { name: 'Cancel' }))

    expect(onConfirm).not.toHaveBeenCalled()
    expect(onClose).toHaveBeenCalled()
  })

  it('keeps Enter away from the red button', async () => {
    const { onConfirm } = open()

    // The focus arrives a tick after the box opens, so the test waits for it.
    await waitFor(() => {
      expect(screen.getByRole('button', { name: 'Cancel' })).toHaveFocus()
    })

    await userEvent.keyboard('{Enter}')

    expect(onConfirm).not.toHaveBeenCalled()
  })
})
