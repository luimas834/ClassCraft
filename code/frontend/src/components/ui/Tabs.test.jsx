import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'

import Tabs from './Tabs.jsx'

const TABS = [
  { value: 'routine', label: 'My routine' },
  { value: 'availability', label: 'My availability' },
]

describe('Tabs', () => {
  it('marks the open tab', () => {
    render(<Tabs label="Teacher" value="routine" onChange={() => {}} tabs={TABS} />)

    expect(screen.getByRole('tab', { name: 'My routine' })).toHaveAttribute(
      'aria-selected',
      'true',
    )
  })

  it('reports the tab that was clicked', async () => {
    const onChange = vi.fn()
    render(<Tabs label="Teacher" value="routine" onChange={onChange} tabs={TABS} />)

    await userEvent.click(screen.getByRole('tab', { name: 'My availability' }))

    expect(onChange).toHaveBeenCalledWith('availability')
  })
})
