import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'

import Switch from './Switch.jsx'

describe('Switch', () => {
  it('says whether it is on', () => {
    render(<Switch checked onChange={() => {}} label="Teacher clashes" />)

    expect(screen.getByRole('switch', { name: 'Teacher clashes' })).toBeChecked()
  })

  it('asks for the other value when it is clicked', async () => {
    const onChange = vi.fn()
    render(<Switch checked={false} onChange={onChange} label="Teacher clashes" />)

    await userEvent.click(screen.getByRole('switch', { name: 'Teacher clashes' }))

    expect(onChange).toHaveBeenCalledWith(true)
  })
})
