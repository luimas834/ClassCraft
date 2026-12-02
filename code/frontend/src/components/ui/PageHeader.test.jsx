import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import PageHeader from './PageHeader.jsx'

describe('PageHeader', () => {
  it('puts the count next to the title', () => {
    render(<PageHeader title="Teachers" count={58} />)

    expect(screen.getByRole('heading', { name: 'Teachers (58)' })).toBeInTheDocument()
  })

  it('leaves the brackets out when there is no count', () => {
    render(<PageHeader title="Teachers" />)

    expect(screen.getByRole('heading', { name: 'Teachers' })).toBeInTheDocument()
  })
})
