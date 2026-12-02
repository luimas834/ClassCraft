import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { SkeletonRows } from './Skeleton.jsx'

describe('SkeletonRows', () => {
  it('shows the eight grey rows a loading list asks for', () => {
    render(<SkeletonRows rows={8} columns={3} />)

    const block = screen.getByRole('status', { name: 'Loading' })
    expect(block.children).toHaveLength(8)
  })
})
