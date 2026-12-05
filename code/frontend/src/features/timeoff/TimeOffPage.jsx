// SCR-17 Time off.
//
// Availability is the rule the committee changes most often, so it has to be
// quick: pick somebody on the left, choose a brush, paint the week. The three
// tabs share one grid component, because the painting is the same for a
// teacher, a room and a class.

import { useMemo, useState } from 'react'
import { useSearchParams } from 'react-router-dom'

import {
  useSaveTimeOff,
  useTimeOff,
  useTimeOffSummary,
} from '../../api/timeOff.js'
import { useGrid } from '../../api/grid.js'
import TimeOffGrid, { cellsToMap, mapToCells } from '../../components/timeoff/TimeOffGrid.jsx'
import Button from '../../components/ui/Button.jsx'
import ConfirmDialog from '../../components/ui/ConfirmDialog.jsx'
import EmptyState from '../../components/ui/EmptyState.jsx'
import ErrorState from '../../components/ui/ErrorState.jsx'
import Input from '../../components/ui/Input.jsx'
import PageHeader from '../../components/ui/PageHeader.jsx'
import SearchBox from '../../components/ui/SearchBox.jsx'
import { SkeletonRows } from '../../components/ui/Skeleton.jsx'
import Tabs from '../../components/ui/Tabs.jsx'
import { notify } from '../../components/ui/Toaster.jsx'

const TABS = [
  { value: 'teacher', label: 'Teachers' },
  { value: 'room', label: 'Rooms' },
  { value: 'class', label: 'Classes' },
]

// Which query name on the address bar picks an item of each kind.
const QUERY_NAMES = { teacher: 'teacher', room: 'room', class: 'class' }

export const DISCARD_QUESTION = 'Discard your changes?'

/** "Choose a teacher on the left." */
export function chooseMessage(owner) {
  const word = owner === 'class' ? 'class' : owner
  return `Choose a ${word} on the left.`
}

/** "Make AKH available all week?" */
export function clearQuestion(label) {
  return `Make ${label} available all week?`
}

/** "18 off · 4 pref", or a dash when the week is untouched. */
export function summaryText(item) {
  const parts = []
  if (item.unavailable) {
    parts.push(`${item.unavailable} off`)
  }
  if (item.preferred) {
    parts.push(`${item.preferred} pref`)
  }
  return parts.length ? parts.join(' · ') : '—'
}

export default function TimeOffPage() {
  const [params, setParams] = useSearchParams()
  const [owner, setOwner] = useState(() => {
    const found = TABS.find((tab) => params.get(QUERY_NAMES[tab.value]))
    return found ? found.value : 'teacher'
  })

  const chosenId = params.get(QUERY_NAMES[owner])
  const summary = useTimeOffSummary(owner)
  const saved = useTimeOff(owner, chosenId)
  const grid = useGrid()
  const save = useSaveTimeOff()

  const [typed, setTyped] = useState('')
  // Null means "not touched yet", so what is shown is simply what is saved.
  // Keeping the edit rather than a copy of the saved week means the grid is
  // never drawn empty for one frame while a copy is being made.
  const [painted, setPainted] = useState(null)
  const [typedReason, setTypedReason] = useState(null)
  // Where the committee wanted to go before being asked about unsaved work.
  const [askingAbout, setAskingAbout] = useState(null)
  const [clearing, setClearing] = useState(false)

  const items = summary.data ?? []
  const days = grid.data ? grid.data.days.filter((day) => day.is_active) : []
  const periods = grid.data ? grid.data.periods : []

  const chosen = items.find((item) => String(item.id) === String(chosenId))

  const savedMap = useMemo(
    () => (saved.data ? cellsToMap(saved.data.cells) : {}),
    [saved.data],
  )

  const savedReason = useMemo(() => {
    if (!saved.data) {
      return ''
    }
    const withReason = saved.data.cells.find((cell) => cell.reason)
    return withReason ? withReason.reason : ''
  }, [saved.data])

  // What the grid shows: the painting if there is any, otherwise the saved week.
  const cells = painted ?? savedMap
  const reason = typedReason ?? savedReason

  const changed =
    (painted !== null && JSON.stringify(painted) !== JSON.stringify(savedMap)) ||
    (typedReason !== null && typedReason !== savedReason)

  function forget() {
    setPainted(null)
    setTypedReason(null)
  }

  function goTo(nextOwner, nextId) {
    const next = new URLSearchParams()
    if (nextId) {
      next.set(QUERY_NAMES[nextOwner], String(nextId))
    }
    // Another item means another week; nothing of this one is carried over.
    forget()
    setOwner(nextOwner)
    setParams(next, { replace: true })
  }

  // Part 7.2: nothing is lost without being asked about first.
  function ask(nextOwner, nextId) {
    if (changed) {
      setAskingAbout({ owner: nextOwner, id: nextId })
      return
    }
    goTo(nextOwner, nextId)
  }

  async function write(nextCells, said) {
    await save.mutateAsync({
      owner,
      id: Number(chosenId),
      cells: mapToCells(nextCells, owner === 'teacher' ? null : reason || null),
    })
    // The saved week is now the shown week again.
    forget()
    notify.done(said)
  }

  const shown = items.filter((item) =>
    item.label.toLowerCase().includes(typed.trim().toLowerCase()),
  )

  return (
    <div>
      <PageHeader title="Time off" />

      <div className="mb-3">
        <Tabs value={owner} onChange={(next) => ask(next, null)} tabs={TABS} label="Time off for" />
      </div>

      <div className="flex flex-col gap-4 lg:flex-row">
        <aside className="w-full shrink-0 rounded-control border border-border bg-surface p-3 lg:w-72">
          <div className="mb-2">
            <SearchBox label="Search" value={typed} onChange={setTyped} />
          </div>

          {summary.isPending ? (
            <SkeletonRows rows={8} columns={1} />
          ) : summary.isError ? (
            <ErrorState message="Could not load the list." onRetry={summary.refetch} />
          ) : (
            <ul className="flex max-h-96 flex-col gap-0.5 overflow-y-auto">
              {shown.map((item) => (
                <li key={item.id}>
                  <button
                    type="button"
                    onClick={() => ask(owner, item.id)}
                    aria-current={String(item.id) === String(chosenId)}
                    className={
                      String(item.id) === String(chosenId)
                        ? 'w-full rounded-control bg-brand-50 px-2 py-1 text-left text-body text-brand-700'
                        : 'w-full rounded-control px-2 py-1 text-left text-body text-text hover:bg-page'
                    }
                  >
                    <span className="flex items-center justify-between gap-2">
                      <span>{item.label}</span>
                      <span className="tabular text-detail text-muted">
                        {summaryText(item)}
                        {item.submitted_at && (
                          <span title="Submitted by the teacher"> ✓</span>
                        )}
                      </span>
                    </span>
                  </button>
                </li>
              ))}
              {shown.length === 0 && (
                <li className="px-2 text-body text-muted">Nothing matches your search.</li>
              )}
            </ul>
          )}
        </aside>

        <section className="min-w-0 flex-1 rounded-control border border-border bg-surface p-3">
          {!chosenId ? (
            <EmptyState title={chooseMessage(owner)} />
          ) : saved.isPending || grid.isPending ? (
            <SkeletonRows rows={5} columns={6} />
          ) : saved.isError ? (
            <ErrorState message="Could not load this grid." onRetry={saved.refetch} />
          ) : (
            <>
              <h2 className="mb-2 text-section font-semibold text-text">
                {chosen ? chosen.label : ''}
              </h2>

              <TimeOffGrid
                value={cells}
                onChange={setPainted}
                days={days}
                periods={periods}
                allowPreferred={owner === 'teacher'}
              />

              {owner !== 'teacher' && (
                <div className="mt-3 max-w-md">
                  <Input
                    id="time-off-reason"
                    label="Reason"
                    value={reason}
                    onChange={(event) => setTypedReason(event.target.value)}
                    error={reason.length > 100 ? 'Use at most 100 characters.' : null}
                  />
                </div>
              )}

              {saved.data && saved.data.submitted_at && (
                <p className="mt-2 text-detail text-muted">
                  Submitted by the teacher on {String(saved.data.submitted_at).slice(0, 10)}
                </p>
              )}

              <div className="mt-3 flex flex-wrap items-center justify-between gap-2">
                <Button
                  variant="secondary"
                  disabled={Object.keys(savedMap).length === 0}
                  onClick={() => setClearing(true)}
                >
                  Clear all
                </Button>

                <div className="flex gap-2">
                  <Button
                    variant="secondary"
                    disabled={!changed}
                    onClick={forget}
                  >
                    Discard changes
                  </Button>
                  <Button
                    variant="primary"
                    disabled={!changed || reason.length > 100}
                    loading={save.isPending}
                    loadingLabel="Saving…"
                    onClick={() => write(cells, 'Time off saved')}
                  >
                    Save
                  </Button>
                </div>
              </div>
            </>
          )}
        </section>
      </div>

      {askingAbout && (
        <ConfirmDialog
          open
          onClose={() => setAskingAbout(null)}
          onConfirm={() => {
            goTo(askingAbout.owner, askingAbout.id)
            setAskingAbout(null)
          }}
          title={DISCARD_QUESTION}
          body="What you painted has not been saved yet."
          confirmLabel="Discard"
        />
      )}

      {clearing && (
        <ConfirmDialog
          open
          onClose={() => setClearing(false)}
          onConfirm={async () => {
            await write({}, 'Time off saved')
            setClearing(false)
          }}
          title={clearQuestion(chosen ? chosen.label : '')}
          body="Every marked cell of this week is removed."
          confirmLabel="Clear all"
        />
      )}
    </div>
  )
}
