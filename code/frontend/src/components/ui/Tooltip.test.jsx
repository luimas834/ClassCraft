import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'

import Tooltip from './Tooltip.jsx'

describe('Tooltip', () => {
  it('stays hidden until the pointer arrives', async () => {
    render(
      <Tooltip text="Edit">
        <button type="button">Thing</button>
      </Tooltip>,
    )

    expect(screen.queryByRole('tooltip')).not.toBeInTheDocument()

    await userEvent.hover(screen.getByRole('button'))

    expect(screen.getByRole('tooltip')).toBeInTheDocument()
  })
})
