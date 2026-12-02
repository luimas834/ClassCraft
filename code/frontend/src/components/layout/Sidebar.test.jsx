import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it } from 'vitest'

import Sidebar, { SIDEBAR_GROUPS } from './Sidebar.jsx'

function show(address) {
  render(
    <MemoryRouter initialEntries={[address]}>
      <Sidebar />
    </MemoryRouter>,
  )
}

describe('Sidebar', () => {
  it('shows every item of Part 7.3', () => {
    show('/app')

    const labels = SIDEBAR_GROUPS.flatMap((group) => group.items).map((item) => item.label)
    expect(labels).toHaveLength(16)
    labels.forEach((label) => {
      expect(screen.getByRole('link', { name: label })).toBeInTheDocument()
    })
  })

  it('shows the group titles', () => {
    show('/app')

    expect(screen.getByText('DATA')).toBeInTheDocument()
    expect(screen.getByText('ROUTINE')).toBeInTheDocument()
    expect(screen.getByText('ADMIN')).toBeInTheDocument()
  })

  it('marks the page that is open', () => {
    show('/app/data/rooms')

    expect(screen.getByRole('link', { name: 'Rooms' })).toHaveAttribute('aria-current', 'page')
    expect(screen.getByRole('link', { name: 'Teachers' })).not.toHaveAttribute('aria-current')
  })

  it('does not mark Dashboard while a data page is open', () => {
    show('/app/data/rooms')

    expect(screen.getByRole('link', { name: 'Dashboard' })).not.toHaveAttribute('aria-current')
  })
})
