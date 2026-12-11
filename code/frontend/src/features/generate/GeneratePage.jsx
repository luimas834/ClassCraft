// SCR-20 Generate: check the data, start the search, watch it, read the end.

import { useEffect, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'

import CheckPanel from './CheckPanel.jsx'
import ProgressPanel from './ProgressPanel.jsx'
import RecentRuns from './RecentRuns.jsx'
import ResultPanel from './ResultPanel.jsx'
import { useRunChecks } from '../../api/checks.js'
import {
  RUNNING_STATUSES,
  useActiveJob,
  useRecentJobs,
  useStartJob,
  useStartExplainJob,
  useStopJob,
} from '../../api/jobs.js'
import { useRoutines } from '../../api/routines.js'
import { useRules } from '../../api/rules.js'
import Button from '../../components/ui/Button.jsx'
import Checkbox from '../../components/ui/Checkbox.jsx'
import ConfirmDialog from '../../components/ui/ConfirmDialog.jsx'
import PageHeader from '../../components/ui/PageHeader.jsx'
import SegmentedControl from '../../components/ui/SegmentedControl.jsx'
import Tooltip from '../../components/ui/Tooltip.jsx'
import { notify } from '../../components/ui/Toaster.jsx'

const TIME_LIMITS = [
  { value: '30', label: '30 s' },
  { value: '60', label: '1 min' },
  { value: '120', label: '2 min' },
  { value: '300', label: '5 min' },
  { value: '600', label: '10 min' },
]

export const CHECK_FIRST = 'Fix the errors found by Check data first'
export const ALREADY_RUNNING = 'Another solver job is already running.'
export const CANCEL_QUESTION = 'Cancel this generation? Nothing will be saved.'

export function whyGenerateIsOff(checkResult, job) {
  if (job && RUNNING_STATUSES.includes(job.status)) {
    return ALREADY_RUNNING
  }
  if (checkResult && checkResult.errors > 0) {
    return CHECK_FIRST
  }
  return null
}

export default function GeneratePage() {
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const baseVersionId = Number(searchParams.get('from')) || null

  const active = useActiveJob()
  const recent = useRecentJobs()
  const routines = useRoutines()
  const rules = useRules()
  const runChecks = useRunChecks()
  const startJob = useStartJob()
  const startExplainJob = useStartExplainJob()
  const stopJob = useStopJob()

  const [checkResult, setCheckResult] = useState(null)
  const [timeLimit, setTimeLimit] = useState('60')
  const [usePreferences, setUsePreferences] = useState(true)
  const [cancelling, setCancelling] = useState(false)
  const [lastEnded, setLastEnded] = useState(null)

  const job = active.data
  const hasPreferences = (rules.data?.preferences ?? []).some((rule) => rule.enabled)
  const isRunning = Boolean(job && RUNNING_STATUSES.includes(job.status))
  const finished = !isRunning ? (job ?? lastEnded) : null

  useEffect(() => {
    if (job && !RUNNING_STATUSES.includes(job.status)) {
      setLastEnded(job)
    }
  }, [job])

  async function check() {
    const answer = await runChecks.mutateAsync()
    setCheckResult(answer)
    return answer
  }

  async function generate(seconds = timeLimit) {
    try {
      await startJob.mutateAsync({
        timeLimitSeconds: Number(seconds),
        usePreferences: hasPreferences && usePreferences,
        baseVersionId,
      })
      setLastEnded(null)
      notify.done('Generation started')
    } catch (problem) {
      if (problem.code === 'check_failed') {
        setCheckResult({
          errors: problem.items?.length ?? 1,
          warnings: 0,
          items: problem.items ?? [],
        })
        notify.problem('Fix the errors found by Check data first.')
        return
      }

      notify.problem(
        problem.code === 'job_running' ? ALREADY_RUNNING : 'Could not start. Try again.',
      )
    }
  }

  async function explain() {
    try {
      const created = await startExplainJob.mutateAsync({
        timeLimitSeconds: Number(timeLimit),
        baseVersionId,
      })

      setLastEnded(null)
      notify.done('Explanation started')

      if (created?.id) {
        navigate(`/app/jobs/${created.id}/conflicts`)
      } else {
        notify.problem('The explanation job started, but its ID was not returned.')
      }
    } catch (problem) {
      notify.problem(
        problem.code === 'job_running' ? ALREADY_RUNNING : 'Could not start explanation. Try again.',
      )
    }
  }

  const blocked = whyGenerateIsOff(checkResult, job)
  const anyStartPending = startJob.isPending || startExplainJob.isPending

  const resultRoutine = finished?.result_version_id
    ? (routines.data ?? []).find((one) => one.id === finished.result_version_id)
    : null

  return (
    <div className="flex flex-col gap-4">
      <PageHeader title="Generate" />

      {baseVersionId && (
        <p className="rounded-control border border-info-bg bg-info-bg px-3 py-2 text-small text-text">
          Starting from draft v{baseVersionId}. Locked cards will keep their slots.
        </p>
      )}

      <CheckPanel result={checkResult} running={runChecks.isPending} onRun={check} />

      <section className="rounded-control border border-border bg-surface p-3">
        <h2 className="text-section font-semibold text-text">2 Generate</h2>

        <div className="mt-2 flex flex-col gap-3">
          <div className="flex flex-wrap items-center gap-2">
            <span className="w-24 text-body text-muted">Time limit</span>
            <SegmentedControl
              label="Time limit"
              value={timeLimit}
              onChange={setTimeLimit}
              options={TIME_LIMITS}
            />
          </div>

          {hasPreferences && (
            <Checkbox
              id="use-preferences"
              label="Use preferences"
              checked={usePreferences}
              onChange={(event) => setUsePreferences(event.target.checked)}
            />
          )}

          <div className="flex flex-wrap justify-end gap-2">
            <Tooltip text={isRunning ? ALREADY_RUNNING : null}>
              <Button
                disabled={isRunning || anyStartPending}
                loading={startExplainJob.isPending}
                loadingLabel="Starting..."
                onClick={explain}
              >
                Explain why
              </Button>
            </Tooltip>

            <Tooltip text={blocked}>
              <Button
                variant="primary"
                disabled={Boolean(blocked) || anyStartPending}
                loading={startJob.isPending}
                loadingLabel="Starting..."
                onClick={() => generate()}
              >
                Generate
              </Button>
            </Tooltip>
          </div>
        </div>
      </section>

      {isRunning && (
        <ProgressPanel
          job={job}
          stopping={stopJob.isPending}
          onStopAndKeep={() => stopJob.mutate({ id: job.id, mode: 'keep' })}
          onCancel={() => setCancelling(true)}
        />
      )}

      {!isRunning && finished && (
        <ResultPanel
          job={finished}
          routine={resultRoutine}
          onGenerateAgain={() => generate()}
          onTryLonger={() => {
            setTimeLimit('300')
            generate('300')
          }}
        />
      )}

      <RecentRuns jobs={recent.data?.items ?? []} />

      {cancelling && (
        <ConfirmDialog
          open
          onClose={() => setCancelling(false)}
          onConfirm={async () => {
            await stopJob.mutateAsync({ id: job.id, mode: 'discard' })
            setCancelling(false)
          }}
          title={CANCEL_QUESTION}
          body="The search stops and the routine it had found is thrown away."
          confirmLabel="Cancel generation"
          confirmLoading={stopJob.isPending}
        />
      )}
    </div>
  )
}