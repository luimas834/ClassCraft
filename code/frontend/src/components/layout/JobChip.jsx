// The chip in the top bar that says a search is running (Part 7.3).
//
// It is on every committee page, so a member can enter data while the solver
// works and still see how long it has been going. When the run ends, the
// toast of Part 7.8 tells them what came of it.

import { Loader2 } from 'lucide-react'
import { useEffect, useRef } from 'react'
import { Link } from 'react-router-dom'

import { RUNNING_STATUSES, useActiveJob } from '../../api/jobs.js'
import { notify } from '../ui/Toaster.jsx'

/** "Generating… 42 s" */
export function chipLabel(job) {
  const doing = job.kind === 'repair' ? 'Repairing' : job.kind === 'explain' ? 'Explaining' : 'Generating'
  return `${doing}… ${job.elapsed_seconds ?? 0} s`
}

/** What the toast says when a job ends, or null when it needs no toast. */
export function endingMessage(job) {
  if (job.status === 'finished' && job.result_version_id) {
    return 'A new routine is ready'
  }
  if (job.status === 'finished') {
    return 'No routine could be made'
  }
  if (job.status === 'failed') {
    return 'Generation failed'
  }
  return null
}

export default function JobChip() {
  const active = useActiveJob()
  const job = active.data
  const wasRunning = useRef(false)

  // The chip is the only thing watching the job on most pages, so it is also
  // what notices that a run has ended.
  useEffect(() => {
    const running = Boolean(job && RUNNING_STATUSES.includes(job.status))

    if (wasRunning.current && job && !running) {
      const message = endingMessage(job)
      if (message) {
        notify.done(message)
      }
    }
    wasRunning.current = running
  }, [job])

  if (!job || !RUNNING_STATUSES.includes(job.status)) {
    return null
  }

  return (
    <Link
      to="/app/generate"
      className="inline-flex h-control items-center gap-2 rounded-control bg-brand-50 px-3
                 text-body text-brand-700 hover:bg-brand-50/80"
    >
      <Loader2 size={16} className="animate-spin" aria-hidden="true" />
      <span className="tabular">{chipLabel(job)}</span>
    </Link>
  )
}
