// Step 3 of SCR-20: what the solver is doing right now.
//
// The three phases of Part 3.3 are drawn in order, with a bar that fills as
// the time limit runs down. SCR-21 and SCR-25 reuse this panel.

import Button from '../../components/ui/Button.jsx'
import { cn } from '../../lib/cn.js'

const PHASES = [
  { key: 'building', title: 'Preparing' },
  { key: 'searching', title: 'Finding a valid routine' },
  { key: 'improving', title: 'Improving' },
]

// The ten widths a bar can have. Tailwind needs the whole class name in the
// source, so the steps are written out instead of worked out.
const WIDTHS = [
  'w-0',
  'w-[10%]',
  'w-[20%]',
  'w-[30%]',
  'w-[40%]',
  'w-[50%]',
  'w-[60%]',
  'w-[70%]',
  'w-[80%]',
  'w-[90%]',
  'w-full',
]

/** How far along the bar is, rounded to one of eleven steps. */
export function barWidth(elapsed, limit) {
  if (!limit) {
    return WIDTHS[0]
  }
  const tenths = Math.round((Math.min(elapsed ?? 0, limit) / limit) * 10)
  return WIDTHS[Math.max(0, Math.min(10, tenths))]
}

export default function ProgressPanel({ job, onStopAndKeep, onCancel, stopping }) {
  const progress = job.progress ?? {}
  const reached = PHASES.findIndex((phase) => phase.key === progress.phase)
  const found = progress.solutions ?? 0

  return (
    <section className="rounded-control border border-border bg-surface p-3">
      <h2 className="text-section font-semibold text-text">3 Progress</h2>

      <ol className="mt-2 flex flex-wrap items-center gap-3">
        {PHASES.map((phase, index) => (
          <li
            key={phase.key}
            className={cn(
              'text-body',
              index < reached ? 'text-success' : index === reached ? 'text-text' : 'text-muted',
            )}
          >
            {/* The mark is decorative; the state is in the word beside it. */}
            <span aria-hidden="true">
              {index < reached ? '✓' : index === reached ? '●' : '○'}{' '}
            </span>
            <span>{phase.title}</span>
            <span className="sr-only">
              {index < reached ? ' done' : index === reached ? ' now' : ' to come'}
            </span>
          </li>
        ))}
      </ol>

      <div
        className="mt-2 h-2 w-full overflow-hidden rounded-full bg-page"
        role="progressbar"
        aria-label="How far the search has got"
        aria-valuenow={job.elapsed_seconds ?? 0}
        aria-valuemin={0}
        aria-valuemax={job.time_limit_seconds}
      >
        <div
          className={cn('h-full bg-brand-600', barWidth(job.elapsed_seconds, job.time_limit_seconds))}
        />
      </div>

      <p className="mt-1 tabular text-body text-muted">
        {job.elapsed_seconds ?? 0} s of {job.time_limit_seconds} s
      </p>
      <p className="text-body text-muted">Routines found: {found}</p>

      <div className="mt-3 flex justify-end gap-2">
        <Button variant="secondary" onClick={onCancel}>
          Cancel
        </Button>
        <Button
          variant="primary"
          disabled={found === 0}
          loading={stopping}
          loadingLabel="Stopping…"
          onClick={onStopAndKeep}
        >
          Stop and keep best
        </Button>
      </div>
    </section>
  )
}
