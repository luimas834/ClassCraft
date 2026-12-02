import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import Badge from './Badge.jsx'

describe('Badge', () => {
  it('shows the word, so colour is never the only signal', () => {
    render(<Badge tone="danger">Clash</Badge>)

    expect(screen.getByText('Clash')).toBeInTheDocument()
  })
})
