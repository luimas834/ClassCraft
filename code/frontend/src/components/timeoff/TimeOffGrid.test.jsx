import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { useState } from 'react'
import { describe, expect, it } from 'vitest'

import TimeOffGrid, { cellsToMap, mapToCells } from './TimeOffGrid.jsx'

const DAYS = [
  { id: 1, name: 'Monday', short_name: 'Mon', sort_order: 1, is_active: true },
  { id: 2, name: 'Tuesday', short_name: 'Tue', sort_order: 2, is_active: true },
]

const PERIODS = [
  { id: 11, number: 1 },
  { id: 12, number: 2 },
]

/** The grid with its own state, the way a screen holds it. */
function Paintable({ allowPreferred = true, readOnly = false, start = {} }) {
  const [value, setValue] = useState(start)
  return (
    <TimeOffGrid
      value={value}
      onChange={setValue}
      days={DAYS}
      periods={PERIODS}
      allowPreferred={allowPreferred}
      readOnly={readOnly}
    />
  )
}

describe('TimeOffGrid', () => {
  it('paints one cell unavailable with the Unavailable brush', async () => {
    const person = userEvent.setup()
    render(<Paintable />)

    const cell = screen.getByRole('button', { name: 'Monday, period 1' })
    expect(cell).toHaveAttribute('aria-pressed', 'false')

    await person.click(cell)
    expect(cell).toHaveAttribute('aria-pressed', 'true')
    expect(cell).toHaveAttribute('title', 'unavailable')
  })

  it('paints preferred when that brush is chosen', async () => {
    const person = userEvent.setup()
    render(<Paintable />)

    await person.click(screen.getByRole('radio', { name: 'Preferred' }))
    await person.click(screen.getByRole('button', { name: 'Tuesday, period 2' }))

    expect(screen.getByRole('button', { name: 'Tuesday, period 2' })).toHaveAttribute(
      'title',
      'preferred',
    )
  })

  it('clears a cell again with the Available brush', async () => {
    const person = userEvent.setup()
    render(<Paintable start={{ '1:11': 'unavailable' }} />)

    const cell = screen.getByRole('button', { name: 'Monday, period 1' })
    expect(cell).toHaveAttribute('title', 'unavailable')

    await person.click(screen.getByRole('radio', { name: 'Available' }))
    await person.click(cell)

    expect(screen.getByRole('button', { name: 'Monday, period 1' })).toHaveAttribute(
      'title',
      'available',
    )
  })

  it('paints a whole row when the day is clicked', async () => {
    const person = userEvent.setup()
    render(<Paintable />)

    await person.click(screen.getByRole('button', { name: 'Paint Monday' }))

    expect(screen.getByRole('button', { name: 'Monday, period 1' })).toHaveAttribute(
      'title',
      'unavailable',
    )
    expect(screen.getByRole('button', { name: 'Monday, period 2' })).toHaveAttribute(
      'title',
      'unavailable',
    )
    // Tuesday is left alone.
    expect(screen.getByRole('button', { name: 'Tuesday, period 1' })).toHaveAttribute(
      'title',
      'available',
    )
  })

  it('paints a whole column when the period number is clicked', async () => {
    const person = userEvent.setup()
    render(<Paintable />)

    await person.click(screen.getByRole('button', { name: 'Paint period 2' }))

    expect(screen.getByRole('button', { name: 'Monday, period 2' })).toHaveAttribute(
      'title',
      'unavailable',
    )
    expect(screen.getByRole('button', { name: 'Tuesday, period 2' })).toHaveAttribute(
      'title',
      'unavailable',
    )
    expect(screen.getByRole('button', { name: 'Monday, period 1' })).toHaveAttribute(
      'title',
      'available',
    )
  })

  it('has no Preferred brush for a room or a class', () => {
    render(<Paintable allowPreferred={false} />)

    expect(screen.getByRole('radio', { name: 'Available' })).toBeInTheDocument()
    expect(screen.getByRole('radio', { name: 'Unavailable' })).toBeInTheDocument()
    expect(screen.queryByRole('radio', { name: 'Preferred' })).not.toBeInTheDocument()
  })

  it('shows no brush and paints nothing when it is read only', async () => {
    const person = userEvent.setup()
    render(<Paintable readOnly start={{ '1:11': 'preferred' }} />)

    expect(screen.queryByRole('radio', { name: 'Unavailable' })).not.toBeInTheDocument()

    const cell = screen.getByRole('button', { name: 'Monday, period 1' })
    await person.click(cell)
    expect(cell).toHaveAttribute('title', 'preferred')
  })

  it('keeps only the cells that are not available when it is stored', () => {
    const map = { '1:11': 'unavailable', '2:12': 'preferred' }
    const cells = mapToCells(map, 'Taken by another department')

    expect(cells).toHaveLength(2)
    const off = cells.find((cell) => cell.status === 'unavailable')
    expect(off).toEqual({
      day_id: 1,
      period_id: 11,
      status: 'unavailable',
      reason: 'Taken by another department',
    })
    // A reason belongs to being unavailable, never to a preference.
    expect(cells.find((cell) => cell.status === 'preferred').reason).toBeNull()
  })

  it('reads the saved cells back into the same map', () => {
    const cells = [
      { day_id: 1, period_id: 11, status: 'unavailable', reason: null },
      { day_id: 2, period_id: 12, status: 'preferred', reason: null },
    ]
    expect(cellsToMap(cells)).toEqual({ '1:11': 'unavailable', '2:12': 'preferred' })
  })
})
