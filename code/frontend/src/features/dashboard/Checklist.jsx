// The six steps that lead from an empty database to a published routine.
//
// Each step owns the buttons that do its work. Check data runs here, right
// under the step, so the committee does not have to leave the dashboard to
// find out whether the data is sound.

import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'

import StepCard from './StepCard.jsx'
import { useRunChecks } from '../../api/checks.js'
import { useSaveSettings } from '../../api/dashboard.js'
import Button from '../../components/ui/Button.jsx'
import ConfirmDialog from '../../components/ui/ConfirmDialog.jsx'
import { notify } from '../../components/ui/Toaster.jsx'

export const GENERATE_BLOCKED = 'Fix the errors found by Check data first'

/** The first step that is not done; that one is opened. */
export function firstOpenStep(steps) {
  const found = (steps ?? []).findIndex((step) => step.state !== 'done')
  return found >= 0 ? found : (steps ?? []).length - 1
}

export default function Checklist({ dashboard }) {
  const navigate = useNavigate()
  const runChecks = useRunChecks()
  const saveSettings = useSaveSettings()

  const steps = dashboard.steps ?? []
  const [opened, setOpened] = useState(() => firstOpenStep(steps))
  const [checkResult, setCheckResult] = useState(null)
  const [askingWindow, setAskingWindow] = useState(false)

  const windowOpen = dashboard.availability?.window_open
  const checkHasErrors = (checkResult ?? dashboard.last_check)?.errors > 0

  async function check() {
    const answer = await runChecks.mutateAsync()
    setCheckResult(answer)
  }

  async function switchWindow() {
    await saveSettings.mutateAsync({ availability_window_open: !windowOpen })
    setAskingWindow(false)
    notify.done('Settings saved')
  }

  return (
    <section className="rounded-control border border-border bg-surface">
      <h2 className="border-b border-border px-3 py-2 text-section font-semibold text-text">
        Getting your routine ready
      </h2>

      <ol>
        {steps.map((step, index) => (
          <StepCard
            key={step.key}
            step={step}
            number={index + 1}
            open={index === opened}
            primary={index === firstOpenStep(steps)}
            onToggle={() => setOpened(index === opened ? -1 : index)}
          >
            {step.key === 'data' && (
              <div className="flex flex-wrap items-center gap-2">
                {dashboard.needs_confirmation > 0 && (
                  <p className="w-full text-body text-warning">
                    {dashboard.needs_confirmation} lessons need confirmation.{' '}
                    <Link
                      to="/app/data/lessons?needs_confirmation=true"
                      className="text-brand-700 hover:underline"
                    >
                      Review
                    </Link>
                  </p>
                )}
                <Button variant="primary" onClick={() => navigate('/app/import')}>
                  Import data
                </Button>
                <Button onClick={() => navigate('/app/data/lessons')}>Open lessons</Button>
              </div>
            )}

            {step.key === 'time_off' && (
              <div className="flex flex-wrap gap-2">
                <Button onClick={() => setAskingWindow(true)}>
                  {windowOpen ? 'Close the window' : 'Open the window for teachers'}
                </Button>
                <Button onClick={() => navigate('/app/data/time-off')}>Time off</Button>
              </div>
            )}

            {step.key === 'rules' && (
              <Button onClick={() => navigate('/app/rules')}>Open rules</Button>
            )}

            {step.key === 'check' && (
              <div>
                <Button
                  variant="primary"
                  loading={runChecks.isPending}
                  loadingLabel="Checking…"
                  onClick={check}
                >
                  Check data
                </Button>

                {checkResult && (
                  <ul className="mt-2 space-y-1">
                    {checkResult.items.map((item) => (
                      <li
                        key={`${item.code}-${item.sentence}`}
                        className="flex flex-wrap items-center gap-2 text-body"
                      >
                        <span className="min-w-0 flex-1">{item.sentence}</span>
                        {item.fix && (
                          <Link to={item.fix.route} className="text-brand-700 hover:underline">
                            Fix
                          </Link>
                        )}
                      </li>
                    ))}
                    {checkResult.items.length === 0 && (
                      <li className="text-body text-success">Nothing is wrong with the data.</li>
                    )}
                  </ul>
                )}
              </div>
            )}

            {step.key === 'generate' && (
              <Button
                variant="primary"
                disabled={checkHasErrors}
                title={checkHasErrors ? GENERATE_BLOCKED : undefined}
                onClick={() => navigate('/app/generate')}
              >
                Generate
              </Button>
            )}

            {step.key === 'publish' && (
              <Button
                variant="primary"
                disabled={!dashboard.latest_draft}
                onClick={() => navigate(step.route)}
              >
                Open routine
              </Button>
            )}
          </StepCard>
        ))}
      </ol>

      {askingWindow && (
        <ConfirmDialog
          open
          onClose={() => setAskingWindow(false)}
          onConfirm={switchWindow}
          title={windowOpen ? 'Close the window?' : 'Open the window for teachers?'}
          body={
            windowOpen
              ? 'Teachers will no longer be able to send their availability.'
              : 'Teachers will be able to enter when they can teach.'
          }
          confirmLabel={windowOpen ? 'Close the window' : 'Open the window'}
          confirmLoading={saveSettings.isPending}
        />
      )}
    </section>
  )
}
