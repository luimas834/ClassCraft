// Tests for the Generate screen (IT-31).

import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import GeneratePage, { ALREADY_RUNNING, CHECK_FIRST, whyGenerateIsOff } from './GeneratePage.jsx'
import { barWidth } from './ProgressPanel.jsx'
import { resultWord } from './RecentRuns.jsx'
import { outcomeOf } from './ResultPanel.jsx'
import { summaryLine } from './CheckPanel.jsx'
import { api } from '../../api/client.js'

vi.mock('../../api/client.js', () => ({
  api: { get: vi.fn(), post: vi.fn(), patch: vi.fn(), delete: vi.fn() },
  ApiError: class ApiError extends Error {},
}))

function show() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter>
        <GeneratePage />
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

function answerWith({ active = null, jobs = [], routines = [] } = {}) {
  api.get.mockImplementation((path) => {
    if (path === '/jobs/active') return Promise.resolve(active)
    if (path === '/jobs') return Promise.resolve({ items: jobs, total: jobs.length })
    if (path === '/routines') return Promise.resolve(routines)
    return Promise.resolve(null)
  })
}

beforeEach(() => {
  vi.clearAllMocks()
})

describe('why Generate is off', () => {
  it('is on when the data is sound and nothing is running', () => {
    expect(whyGenerateIsOff({ errors: 0, warnings: 2 }, null)).toBeNull()
  })

  it('is off while the checks found errors', () => {
    expect(whyGenerateIsOff({ errors: 1 }, null)).toBe(CHECK_FIRST)
  })

  it('is off while another job is going', () => {
    expect(whyGenerateIsOff(null, { status: 'running' })).toBe(ALREADY_RUNNING)
  })
})

describe('the check summary line', () => {
  it('says how many of each were found', () => {
    expect(summaryLine({ errors: 0, warnings: 2 })).toBe('No errors · 2 warnings')
    expect(summaryLine({ errors: 3, warnings: 1 })).toBe('3 errors · 1 warnings')
  })
})

describe('the progress bar', () => {
  it('fills in steps of a tenth', () => {
    expect(barWidth(0, 60)).toBe('w-0')
    expect(barWidth(30, 60)).toBe('w-[50%]')
    expect(barWidth(60, 60)).toBe('w-full')
  })

  it('never runs past the end', () => {
    expect(barWidth(900, 60)).toBe('w-full')
  })
})

describe('what each ending says', () => {
  it('names the best possible routine', () => {
    const answer = outcomeOf({ status: 'finished', outcome: 'optimal', score: 42 }, 'Routine v5', 307)

    expect(answer.tone).toBe('green')
    expect(answer.text).toContain('All 307 cards are placed')
    expect(answer.text).toContain('the best possible for these rules')
  })

  it('says plainly when no routine can exist', () => {
    const answer = outcomeOf({ status: 'finished', outcome: 'infeasible' }, 'x', 0)

    expect(answer.tone).toBe('red')
    expect(answer.text).toBe('No routine can follow all the rules.')
  })

  it('reports a cancelled run in grey', () => {
    const answer = outcomeOf({ status: 'cancelled' }, 'x', 0)

    expect(answer.tone).toBe('grey')
    expect(answer.text).toBe('Generation was cancelled.')
  })

  it('repeats the message of a failure', () => {
    const answer = outcomeOf({ status: 'failed', error: 'the worker restarted' }, 'x', 0)

    expect(answer.text).toBe('Generation failed: the worker restarted')
  })

  it('tells the member the time ran out', () => {
    const answer = outcomeOf(
      { status: 'finished', outcome: 'no_solution', time_limit_seconds: 60 },
      'x',
      0,
    )

    expect(answer.tone).toBe('amber')
    expect(answer.text).toContain('No routine was found in 60 seconds')
  })
})

describe('the recent runs table', () => {
  it('turns a job into one word', () => {
    expect(resultWord({ status: 'finished', outcome: 'optimal' })).toBe('Routine ready')
    expect(resultWord({ status: 'cancelled' })).toBe('Cancelled')
    expect(resultWord({ status: 'finished', outcome: 'infeasible' })).toBe('Impossible')
  })
})

describe('the screen', () => {
  it('lists what Check data found, each with a Fix link', async () => {
    answerWith()
    api.post.mockResolvedValue({
      errors: 1,
      warnings: 0,
      items: [
        {
          code: 'PC-05',
          level: 'error',
          sentence: 'MTM must teach 18 periods but is available for 0.',
          fix: { label: 'Open this teacher', route: '/app/data/time-off?teacher=1' },
        },
      ],
    })

    show()
    await userEvent.click(await screen.findByRole('button', { name: 'Check data' }))

    expect(
      await screen.findByText('MTM must teach 18 periods but is available for 0.'),
    ).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Fix' })).toBeInTheDocument()
  })

  it('switches Generate off once the checks found an error', async () => {
    answerWith()
    api.post.mockResolvedValue({ errors: 1, warnings: 0, items: [] })

    show()
    await userEvent.click(await screen.findByRole('button', { name: 'Check data' }))

    await waitFor(() => {
      expect(screen.getByRole('button', { name: 'Generate' })).toBeDisabled()
    })
  })

  it('shows the phase and the counts while a job runs', async () => {
    answerWith({
      active: {
        id: 1,
        kind: 'generate',
        status: 'running',
        time_limit_seconds: 60,
        elapsed_seconds: 24,
        progress: { phase: 'searching', solutions: 3 },
      },
    })

    show()

    expect(await screen.findByText('Finding a valid routine')).toBeInTheDocument()
    expect(screen.getByText('24 s of 60 s')).toBeInTheDocument()
    expect(screen.getByText('Routines found: 3')).toBeInTheDocument()
  })

  it('keeps Stop and keep best dead until a routine has been found', async () => {
    answerWith({
      active: {
        id: 1,
        kind: 'generate',
        status: 'running',
        time_limit_seconds: 60,
        elapsed_seconds: 2,
        progress: { phase: 'searching', solutions: 0 },
      },
    })

    show()

    expect(await screen.findByRole('button', { name: 'Stop and keep best' })).toBeDisabled()
  })

  it('asks before cancelling a run', async () => {
    answerWith({
      active: {
        id: 1,
        kind: 'generate',
        status: 'running',
        time_limit_seconds: 60,
        elapsed_seconds: 2,
        progress: { phase: 'searching', solutions: 1 },
      },
    })

    show()
    await userEvent.click(await screen.findByRole('button', { name: 'Cancel' }))

    expect(
      await screen.findByText('Cancel this generation? Nothing will be saved.'),
    ).toBeInTheDocument()
    expect(api.post).not.toHaveBeenCalled()
  })

  it('shows the result of the last run', async () => {
    answerWith({
      active: {
        id: 1,
        kind: 'generate',
        status: 'finished',
        outcome: 'optimal',
        time_limit_seconds: 60,
        elapsed_seconds: 12,
        result_version_id: 5,
        progress: {},
      },
      routines: [{ id: 5, name: 'Routine v5', status: 'draft', cards: 307 }],
    })

    show()

    expect(await screen.findByText(/Routine v5 is ready/)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Open routine' })).toBeInTheDocument()
  })
})
