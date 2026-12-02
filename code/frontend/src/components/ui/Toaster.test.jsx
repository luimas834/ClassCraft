import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import Toaster, { notify } from './Toaster.jsx'

describe('Toaster', () => {
  it('shows a message that a screen asks for', async () => {
    render(<Toaster />)

    notify.done('Teacher saved')

    expect(await screen.findByText('Teacher saved')).toBeInTheDocument()
  })
})
