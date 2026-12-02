import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'

import SegmentedControl from './SegmentedControl.jsx'

const VIEWS = [
  { value: 'class', label: 'Class' },
  { value: 'teacher', label: 'Teacher' },
]

describe('SegmentedControl', () => {
  it('marks exactly one choice', () => {
    render(<SegmentedControl label="View" value="class" onChange={() => {}} options={VIEWS} />)

    expect(screen.getByRole('radio', { name: 'Class' })).toBeChecked()
    expect(screen.getByRole('radio', { name: 'Teacher' })).not.toBeChecked()
  })

  it('reports the other choice when it is clicked', async () => {
    const onChange = vi.fn()
    render(<SegmentedControl label="View" value="class" onChange={onChange} options={VIEWS} />)

    await userEvent.click(screen.getByRole('radio', { name: 'Teacher' }))

    expect(onChange).toHaveBeenCalledWith('teacher')
  })
})
