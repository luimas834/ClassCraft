import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'

import Select from './Select.jsx'

const KINDS = [
  { value: 'classroom', label: 'Classroom' },
  { value: 'lab', label: 'Lab' },
]

describe('Select', () => {
  it('offers every choice and the placeholder', () => {
    render(<Select id="kind" label="Type" options={KINDS} placeholder="Choose a type" />)

    expect(screen.getByRole('option', { name: 'Choose a type' })).toBeInTheDocument()
    expect(screen.getByRole('option', { name: 'Lab' })).toBeInTheDocument()
  })

  it('reports the chosen value', async () => {
    render(<Select id="kind" label="Type" options={KINDS} defaultValue="classroom" />)

    await userEvent.selectOptions(screen.getByLabelText('Type'), 'lab')

    expect(screen.getByLabelText('Type')).toHaveValue('lab')
  })

  it('shows its error message', () => {
    render(<Select id="kind" label="Type" options={KINDS} error="Choose a type." />)

    expect(screen.getByText('Choose a type.')).toBeInTheDocument()
  })
})
