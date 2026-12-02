import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'

import Checkbox from './Checkbox.jsx'

describe('Checkbox', () => {
  it('can be ticked by clicking its label', async () => {
    render(<Checkbox id="external" label="Part-time or from another department" />)

    const box = screen.getByLabelText('Part-time or from another department')
    expect(box).not.toBeChecked()

    await userEvent.click(box)

    expect(box).toBeChecked()
  })
})
