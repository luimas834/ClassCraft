import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import Button from './Button.jsx'
import EmptyState from './EmptyState.jsx'

describe('EmptyState', () => {
  it('is never a dead end: it carries the button that fills it', () => {
    render(
      <EmptyState
        title="No teachers yet."
        actions={
          <>
            <Button variant="primary">Add teacher</Button>
            <Button variant="secondary">Import data</Button>
          </>
        }
      />,
    )

    expect(screen.getByText('No teachers yet.')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Add teacher' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Import data' })).toBeInTheDocument()
  })
})
