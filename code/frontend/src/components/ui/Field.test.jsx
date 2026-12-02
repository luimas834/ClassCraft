import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import Field from './Field.jsx'

describe('Field', () => {
  it('hands the message ids to the control inside it', () => {
    render(
      <Field id="code" label="Code" required error="Enter a code.">
        {({ errorId }) => <input id="code" aria-describedby={errorId} />}
      </Field>,
    )

    expect(screen.getByLabelText(/Code/)).toHaveAttribute('aria-describedby', 'code-error')
    expect(screen.getByText('Enter a code.')).toBeInTheDocument()
  })
})
