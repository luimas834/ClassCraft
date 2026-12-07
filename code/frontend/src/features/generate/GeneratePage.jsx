// SCR-20 Generate: check the data, start the search, watch it, read the end.
//
// Three steps down the page. The search itself runs in the worker, so this
// screen only writes a job row and then asks once a second how far it has
// got. Leaving the page does not stop anything.

import { useEffect, useState } from 'react'

import CheckPanel from './CheckPanel.jsx'
import ProgressPanel from './ProgressPanel.jsx'
import RecentRuns from './RecentRuns.jsx'
import ResultPanel from './ResultPanel.jsx'
import { useRunChecks } from '../../api/checks.js'
import { RUNNING_STATUSES, useActiveJob, useRecentJobs, useStartJob, useStopJob } from '../../api/jobs.js'
import { useRoutines } from '../../api/routines.js'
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
export const ALREADY_RUNNING = 'Another generation is already running.'
export const CANCEL_QUESTION = 'Cancel this generation? Nothing will be saved.'

/** Why the Generate button is dead, or null when it is alive. */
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
  const active = useActiveJob()
  const recent = useRecentJobs()
  const routines = useRoutines()
  const runChecks = useRunChecks()
  const startJob = useStartJob()
  const stopJob = useStopJob()

  const [checkResult, setCheckResult] = useState(null)
  const [timeLimit, setTimeLimit] = useState('60')
  const [usePreferences, setUsePreferences] = useState(true)
  const [cancelling, setCancelling] = useState(false)
  const [lastEnded, setLastEnded] = useState(null)

  const job = active.data
  const isRunning = Boolean(job && RUNNING_STATUSES.includes(job.status))
  const finished = !isRunning ? (job ?? lastEnded) : null

  // When a run ends, the job stops being the active one, so it is kept here
  // in order to keep its result on screen.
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
        usePreferences,
      })
      setLastEnded(null)
      notify.done('Generation started')
    } catch (problem) {
      if (problem.code === 'check_failed') {
        // The server ran the tests again and found an error, so the panel
        // shows exactly what it found.
        setCheckResult({ errors: problem.items?.length ?? 1, warnings: 0, items: problem.items ?? [] })
        notify.problem('Fix the errors found by Check data first.')
        return
      }
      notify.problem(problem.code === 'job_running' ? ALREADY_RUNNING : 'Could not start. Try again.')
    }
  }

  const blocked = whyGenerateIsOff(checkResult, job)

  const resultRoutine = finished?.result_version_id
    ? (routines.data ?? []).find((one) => one.id === finished.result_version_id)
    : null

  return (
    <div className="flex flex-col gap-4">
      <PageHeader title="Generate" />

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

          <Checkbox
            id="use-preferences"
            label="Use preferences"
            checked={usePreferences}
            onChange={(event) => setUsePreferences(event.target.checked)}
          />

          <div className="flex justify-end">
            <Tooltip text={blocked}>
              <Button
                variant="primary"
                disabled={Boolean(blocked)}
                loading={startJob.isPending}
                loadingLabel="Starting…"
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
