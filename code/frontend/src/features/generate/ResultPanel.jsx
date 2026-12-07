// What a finished job says, in the six endings of SCR-20.
//
// Every ending has its own colour, its own sentence and its own next button,
// so the committee is never left reading a status word and guessing.

import { useNavigate } from 'react-router-dom'

import Button from '../../components/ui/Button.jsx'
import { cn } from '../../lib/cn.js'

const TONES = {
  green: 'border-success-bg bg-success-bg text-success',
  red: 'border-danger-bg bg-danger-bg text-danger',
  amber: 'border-warning-bg bg-warning-bg text-warning',
  grey: 'border-border bg-page text-muted',
}

/** The colour and the sentence that belong to how a job ended. */
export function outcomeOf(job, routineName, cards) {
  if (job.status === 'cancelled') {
    return { tone: 'grey', text: 'Generation was cancelled.' }
  }
  if (job.status === 'failed') {
    return { tone: 'red', text: `Generation failed: ${job.error ?? 'unknown reason'}` }
  }
  if (job.outcome === 'optimal') {
    return {
      tone: 'green',
      text: `${routineName} is ready. All ${cards} cards are placed. Score ${job.score ?? '—'} — the best possible for these rules.`,
    }
  }
  if (job.outcome === 'feasible') {
    return {
      tone: 'green',
      text: `${routineName} is ready. All ${cards} cards are placed. Score ${job.score ?? '—'}. The time limit was reached; a longer run may improve preferences.`,
    }
  }
  if (job.outcome === 'infeasible') {
    return { tone: 'red', text: 'No routine can follow all the rules.' }
  }
  return {
    tone: 'amber',
    text: `No routine was found in ${job.time_limit_seconds} seconds. The data may be very tight.`,
  }
}

export default function ResultPanel({ job, routine, onGenerateAgain, onTryLonger }) {
  const navigate = useNavigate()
  const name = routine ? routine.name : 'The routine'
  const cards = routine ? (routine.cards ?? '') : ''
  const { tone, text } = outcomeOf(job, name, cards)

  return (
    <section className={cn('rounded-control border p-3', TONES[tone])}>
      <h2 className="text-section font-semibold">Result</h2>
      <p className="mt-1 text-body">{text}</p>

      <div className="mt-3 flex flex-wrap gap-2">
        {job.result_version_id && (
          <Button variant="primary" onClick={() => navigate(`/app/routines/${job.result_version_id}`)}>
            Open routine
          </Button>
        )}

        {job.outcome === 'infeasible' && (
          <>
            <Button variant="primary" onClick={() => navigate(`/app/jobs/${job.id}/conflicts`)}>
              Why is it impossible?
            </Button>
            <Button onClick={() => navigate('/app/rules')}>Open rules</Button>
          </>
        )}

        {job.outcome === 'no_solution' && (
          <>
            <Button variant="primary" onClick={onTryLonger}>
              Try with 5 minutes
            </Button>
            <Button onClick={() => navigate(`/app/jobs/${job.id}/conflicts`)}>
              Why is it impossible?
            </Button>
          </>
        )}

        {job.status === 'failed' ? (
          <Button variant="primary" onClick={onGenerateAgain}>
            Try again
          </Button>
        ) : (
          job.outcome !== 'infeasible' &&
          job.outcome !== 'no_solution' && (
            <Button onClick={onGenerateAgain}>Generate again</Button>
          )
        )}
      </div>
    </section>
  )
}
