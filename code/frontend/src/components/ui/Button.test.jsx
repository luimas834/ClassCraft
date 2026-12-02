import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'

import Button from './Button.jsx'

describe('Button', () => {
  it('shows its label and can be pressed', async () => {
    const onClick = vi.fn()
    render(<Button onClick={onClick}>Add teacher</Button>)

    await userEvent.click(screen.getByRole('button', { name: 'Add teacher' }))

    expect(onClick).toHaveBeenCalledTimes(1)
  })

  it('cannot be pressed while it is loading and shows the waiting label', async () => {
    const onClick = vi.fn()
    render(
      <Button loading loadingLabel="Saving…" onClick={onClick}>
        Save
      </Button>,
    )

    const button = screen.getByRole('button', { name: /Saving…/ })
    expect(button).toBeDisabled()

    await userEvent.click(button)
    expect(onClick).not.toHaveBeenCalled()
  })

  it('is disabled when asked', () => {
    render(<Button disabled>Save</Button>)

    expect(screen.getByRole('button', { name: 'Save' })).toBeDisabled()
  })
})
