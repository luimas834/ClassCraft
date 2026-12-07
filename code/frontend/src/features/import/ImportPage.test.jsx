// Tests for the import wizard (IT-34).

import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import ImportPage from './ImportPage.jsx'
import { savedLine } from './DoneStep.jsx'
import { looksRight, TOO_BIG, WRONG_KIND } from './FileStep.jsx'
import { errorCsv, totalsLine } from './PreviewStep.jsx'
import { api } from '../../api/client.js'

vi.mock('../../api/client.js', () => ({
  api: { get: vi.fn(), post: vi.fn(), upload: vi.fn() },
  ApiError: class ApiError extends Error {},
}))

const REPORT_WITH_ERRORS = {
  can_commit: true,
  totals: { new: 2, update: 0, error: 1, skip: 0 },
  sheets: [
    {
      name: 'Teachers',
      rows: [
        { row: 2, status: 'new', values: { code: 'AA', name: 'Able Teacher' }, errors: [] },
        { row: 3, status: 'new', values: { code: 'BB', name: 'Brave Teacher' }, errors: [] },
        {
          row: 4,
          status: 'error',
          values: { code: 'CC', name: '' },
          errors: [{ field: 'name', message: 'Required value missing: name' }],
        },
      ],
    },
  ],
  saved: null,
}

function show() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter>
        <ImportPage />
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

function aWorkbook(name = 'data.xlsx') {
  return new File(['x'], name, {
    type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
  })
}

beforeEach(() => {
  vi.clearAllMocks()
})

describe('the file checks the browser does first', () => {
  it('accepts the right extension for each source', () => {
    expect(looksRight(aWorkbook(), 'excel')).toBe(true)
    expect(looksRight(aWorkbook('notes.csv'), 'excel')).toBe(false)
    expect(looksRight(aWorkbook('notes.csv'), 'csv')).toBe(true)
  })

  it('has a sentence for each refusal', () => {
    expect(TOO_BIG).toBe('The file is larger than 5 MB.')
    expect(WRONG_KIND).toContain('.xlsx')
  })
})

describe('the preview', () => {
  it('counts what would happen', () => {
    expect(totalsLine({ new: 214, update: 12, error: 3, skip: 0 })).toBe(
      '214 new · 12 will be updated · 3 with errors · 0 skipped',
    )
  })

  it('builds a CSV of only the broken rows', () => {
    const csv = errorCsv(REPORT_WITH_ERRORS)

    expect(csv.split('\n')).toHaveLength(2)
    expect(csv).toContain('Required value missing: name')
  })
})

describe('the last step', () => {
  it('says how many rows of each kind were saved', () => {
    expect(savedLine({ saved: { Teachers: 58, Rooms: 31 } })).toBe(
      'Imported 89 rows: 58 teachers, 31 rooms',
    )
  })

  it('says plainly when nothing went in', () => {
    expect(savedLine({ saved: {} })).toBe('Nothing was imported.')
  })
})

describe('the wizard', () => {
  it('will not go on until a source is chosen', async () => {
    show()

    expect(screen.getByRole('button', { name: 'Next' })).toBeDisabled()
  })

  it('shows the aSc card as not ready yet', () => {
    show()

    expect(screen.getByText('Available soon')).toBeInTheDocument()
  })

  it('keeps Check file dead until a file is chosen', async () => {
    show()
    await userEvent.click(screen.getByText('Excel workbook'))
    await userEvent.click(screen.getByRole('button', { name: 'Next' }))

    expect(screen.getByRole('button', { name: 'Check file' })).toBeDisabled()
  })

  it('shows the row problems and filters to them', async () => {
    api.upload.mockResolvedValue(REPORT_WITH_ERRORS)

    show()
    await userEvent.click(screen.getByText('Excel workbook'))
    await userEvent.click(screen.getByRole('button', { name: 'Next' }))
    await userEvent.upload(screen.getByLabelText('Choose a file'), aWorkbook())
    await userEvent.click(screen.getByRole('button', { name: 'Check file' }))

    expect(await screen.findByText('Required value missing: name')).toBeInTheDocument()
    // The error filter is on by default when there are errors, so the two
    // good rows are out of sight.
    expect(screen.queryByText('Able Teacher')).not.toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Import 2 valid rows' })).toBeEnabled()
  })

  it('will not import when no row is valid', async () => {
    api.upload.mockResolvedValue({
      ...REPORT_WITH_ERRORS,
      can_commit: false,
      totals: { new: 0, update: 0, error: 1, skip: 0 },
    })

    show()
    await userEvent.click(screen.getByText('Excel workbook'))
    await userEvent.click(screen.getByRole('button', { name: 'Next' }))
    await userEvent.upload(screen.getByLabelText('Choose a file'), aWorkbook())
    await userEvent.click(screen.getByRole('button', { name: 'Check file' }))

    expect(await screen.findByRole('button', { name: 'Import 0 valid rows' })).toBeDisabled()
  })

  it('shows what was saved on the last step', async () => {
    api.upload
      .mockResolvedValueOnce(REPORT_WITH_ERRORS)
      .mockResolvedValueOnce({ ...REPORT_WITH_ERRORS, saved: { Teachers: 2 } })

    show()
    await userEvent.click(screen.getByText('Excel workbook'))
    await userEvent.click(screen.getByRole('button', { name: 'Next' }))
    await userEvent.upload(screen.getByLabelText('Choose a file'), aWorkbook())
    await userEvent.click(screen.getByRole('button', { name: 'Check file' }))
    await userEvent.click(await screen.findByRole('button', { name: 'Import 2 valid rows' }))

    expect(await screen.findByText('Imported 2 rows: 2 teachers')).toBeInTheDocument()
  })

  it('shows a file the server could not read back on step 2', async () => {
    api.upload.mockRejectedValue(
      Object.assign(new Error('x'), {
        code: 'unreadable_file',
        message: 'This file could not be read. Is it a real .xlsx file?',
      }),
    )

    show()
    await userEvent.click(screen.getByText('Excel workbook'))
    await userEvent.click(screen.getByRole('button', { name: 'Next' }))
    await userEvent.upload(screen.getByLabelText('Choose a file'), aWorkbook())
    await userEvent.click(screen.getByRole('button', { name: 'Check file' }))

    await waitFor(() => {
      expect(
        screen.getByText('This file could not be read. Is it a real .xlsx file?'),
      ).toBeInTheDocument()
    })
  })
})
