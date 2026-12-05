// SCR-16 Period grid.
//
// The grid is the week itself: which days are taught, when each period runs,
// where a long lesson may begin, and where the break is. The screen holds a
// local copy of both lists and sends each as a whole, because their order is
// their meaning: the server renumbers the periods from the order it receives.

import { useEffect, useMemo, useState } from 'react'
import { ChevronDown, ChevronUp, Plus, X } from 'lucide-react'

import { useGrid, useSaveDays, useSavePeriods } from '../../api/grid.js'
import Button from '../../components/ui/Button.jsx'
import Checkbox from '../../components/ui/Checkbox.jsx'
import ConfirmDialog from '../../components/ui/ConfirmDialog.jsx'
import Dialog from '../../components/ui/Dialog.jsx'
import ErrorState from '../../components/ui/ErrorState.jsx'
import IconButton from '../../components/ui/IconButton.jsx'
import PageHeader from '../../components/ui/PageHeader.jsx'
import { SkeletonRows } from '../../components/ui/Skeleton.jsx'
import { notify } from '../../components/ui/Toaster.jsx'

export const CHANGE_WARNING = 'Changing the grid can remove placed cards from draft routines.'
export const KEEP_A_DAY = 'Keep at least one day.'
export const END_AFTER_START = 'The end time must be after the start time.'
export const BLOCK_HELP = 'A lesson of two or more periods may begin at this period.'
export const BREAK_HELP = 'A break such as lunch follows; no lesson runs across it.'

/** "Period 3 overlaps period 2." in the words of SCR-16. */
export function overlapMessage(later, earlier) {
  return `Period ${later} overlaps period ${earlier}.`
}

/** Minutes since midnight, so two times can be compared. */
function minutes(time) {
  const [hours, mins] = String(time).split(':')
  return Number(hours) * 60 + Number(mins)
}

/** "08:00:00" from the API becomes "08:00" for a time input. */
function asTimeValue(time) {
  return String(time).slice(0, 5)
}

/** Every rule of SCR-16 that the periods break, in the order they are shown. */
export function checkPeriods(periods) {
  return periods.map((period, index) => {
    if (minutes(period.end_time) <= minutes(period.start_time)) {
      return END_AFTER_START
    }
    // Only the period before matters: the list is kept in time order, so an
    // overlap with any earlier one shows up as an overlap with its neighbour.
    const before = periods[index - 1]
    if (before && minutes(period.start_time) < minutes(before.end_time)) {
      return overlapMessage(index + 1, index)
    }
    return null
  })
}

export function checkDays(days) {
  if (!days.some((day) => day.is_active)) {
    return KEEP_A_DAY
  }
  return null
}

function DaysCard({ days, onChange }) {
  function move(index, by) {
    const next = [...days]
    const to = index + by
    if (to < 0 || to >= next.length) {
      return
    }
    ;[next[index], next[to]] = [next[to], next[index]]
    onChange(next)
  }

  return (
    <section className="w-full shrink-0 rounded-control border border-border bg-surface p-3 lg:w-80">
      <h2 className="mb-2 text-section font-semibold text-text">Days</h2>
      <ul className="flex flex-col gap-1">
        {days.map((day, index) => (
          <li key={day.id} className="flex items-center justify-between gap-2 rounded-control px-1 py-0.5">
            <Checkbox
              id={`day-${day.id}`}
              label={`${day.name}  ${day.short_name}`}
              checked={day.is_active}
              onChange={(event) =>
                onChange(
                  days.map((old, at) =>
                    at === index ? { ...old, is_active: event.target.checked } : old,
                  ),
                )
              }
            />
            <span className="flex items-center gap-0.5">
              <IconButton
                icon={ChevronUp}
                label={`Move ${day.name} up`}
                onClick={() => move(index, -1)}
              />
              <IconButton
                icon={ChevronDown}
                label={`Move ${day.name} down`}
                onClick={() => move(index, 1)}
              />
            </span>
          </li>
        ))}
      </ul>
    </section>
  )
}

function PeriodsCard({ periods, problems, onChange, onRemove }) {
  function change(index, updates) {
    onChange(periods.map((old, at) => (at === index ? { ...old, ...updates } : old)))
  }

  return (
    <section className="min-w-0 flex-1 rounded-control border border-border bg-surface p-3">
      <h2 className="mb-2 text-section font-semibold text-text">Periods</h2>

      <div className="overflow-x-auto">
        <table className="w-full text-body">
          <caption className="sr-only">The periods of one day</caption>
          <thead>
            <tr className="text-left text-detail text-muted">
              <th scope="col" className="p-1">No</th>
              <th scope="col" className="p-1">Starts</th>
              <th scope="col" className="p-1">Ends</th>
              <th scope="col" className="p-1" title={BLOCK_HELP}>Block can start here</th>
              <th scope="col" className="p-1" title={BREAK_HELP}>Break after</th>
              <th scope="col" className="p-1"><span className="sr-only">Remove</span></th>
            </tr>
          </thead>
          <tbody>
            {periods.map((period, index) => (
              <tr key={period.id ?? `new-${index}`} className="border-t border-border align-top">
                <td className="tabular p-1">{index + 1}</td>
                <td className="p-1">
                  <input
                    type="time"
                    aria-label={`Period ${index + 1} starts`}
                    value={asTimeValue(period.start_time)}
                    onChange={(event) => change(index, { start_time: event.target.value })}
                    className="rounded-control border border-border bg-surface px-1 py-0.5 text-body text-text"
                  />
                  {problems[index] && (
                    <p className="text-detail text-danger">{problems[index]}</p>
                  )}
                </td>
                <td className="p-1">
                  <input
                    type="time"
                    aria-label={`Period ${index + 1} ends`}
                    value={asTimeValue(period.end_time)}
                    onChange={(event) => change(index, { end_time: event.target.value })}
                    className="rounded-control border border-border bg-surface px-1 py-0.5 text-body text-text"
                  />
                </td>
                {/* A bare box in a table cell: the column heading is the
                    label a person reads, and aria-label is the one a screen
                    reader gets, so no visible text is repeated in every row. */}
                <td className="p-1">
                  <input
                    type="checkbox"
                    aria-label={`Block can start at period ${index + 1}`}
                    checked={period.starts_block}
                    onChange={(event) => change(index, { starts_block: event.target.checked })}
                    className="h-4 w-4 rounded border-border text-brand-600"
                  />
                </td>
                <td className="p-1">
                  <input
                    type="checkbox"
                    aria-label={`Break after period ${index + 1}`}
                    checked={period.break_after}
                    onChange={(event) => change(index, { break_after: event.target.checked })}
                    className="h-4 w-4 rounded border-border text-brand-600"
                  />
                </td>
                <td className="p-1">
                  <IconButton
                    icon={X}
                    label={`Remove period ${index + 1}`}
                    onClick={() => onRemove(index)}
                  />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="mt-2">
        <Button
          variant="secondary"
          icon={Plus}
          onClick={() =>
            onChange([
              ...periods,
              {
                id: null,
                start_time: '17:00',
                end_time: '18:15',
                starts_block: false,
                break_after: false,
              },
            ])
          }
        >
          Add period
        </Button>
      </div>
    </section>
  )
}

/** The strip under the cards: the periods in a row, with the breaks between. */
function Preview({ periods }) {
  return (
    <div className="flex flex-wrap items-center gap-1" aria-label="Preview">
      <span className="text-body text-muted">Preview:</span>
      {periods.map((period, index) => (
        <span key={period.id ?? `new-${index}`} className="flex items-center gap-1">
          <span className="tabular rounded-control border border-border bg-surface px-2 py-0.5 text-body text-text">
            {index + 1}
          </span>
          {period.break_after && <span className="px-1 text-detail text-muted">break</span>}
        </span>
      ))}
    </div>
  )
}

export default function PeriodGridPage() {
  const { data, isPending, isError, refetch } = useGrid()
  const saveDays = useSaveDays()
  const savePeriods = useSavePeriods()

  const [days, setDays] = useState([])
  const [periods, setPeriods] = useState([])
  const [removeFor, setRemoveFor] = useState(null)
  // What the server listed when it refused to drop something still in use.
  const [stillUsed, setStillUsed] = useState(null)

  // The saved grid is the starting point every time it arrives or comes back.
  useEffect(() => {
    if (!data) {
      return
    }
    setDays(data.days)
    setPeriods(data.periods)
  }, [data])

  const problems = useMemo(() => checkPeriods(periods), [periods])
  const dayProblem = checkDays(days)

  const changed = useMemo(() => {
    if (!data) {
      return false
    }
    return (
      JSON.stringify(days) !== JSON.stringify(data.days) ||
      JSON.stringify(periods) !== JSON.stringify(data.periods)
    )
  }, [data, days, periods])

  const valid = !dayProblem && problems.every((problem) => !problem) && periods.length > 0

  // Part 7.2: leaving with unsaved work asks first.
  useEffect(() => {
    if (!changed) {
      return undefined
    }
    function ask(event) {
      event.preventDefault()
      event.returnValue = ''
    }
    window.addEventListener('beforeunload', ask)
    return () => window.removeEventListener('beforeunload', ask)
  }, [changed])

  async function save() {
    try {
      await saveDays.mutateAsync(
        days.map((day) => ({
          id: day.id,
          name: day.name,
          short_name: day.short_name,
          is_active: day.is_active,
        })),
      )
      await savePeriods.mutateAsync(
        periods.map((period) => ({
          id: period.id,
          start_time: `${asTimeValue(period.start_time)}:00`,
          end_time: `${asTimeValue(period.end_time)}:00`,
          starts_block: period.starts_block,
          break_after: period.break_after,
        })),
      )
      notify.done('Period grid saved')
    } catch (error) {
      if (error.code === 'in_use') {
        setStillUsed(error.message)
        return
      }
      notify.problem(error.message)
    }
  }

  function discard() {
    setDays(data.days)
    setPeriods(data.periods)
  }

  if (isPending) {
    return (
      <div>
        <PageHeader title="Period grid" />
        <SkeletonRows rows={6} columns={6} />
      </div>
    )
  }

  if (isError) {
    return (
      <div>
        <PageHeader title="Period grid" />
        <ErrorState message="Could not load the period grid." onRetry={refetch} />
      </div>
    )
  }

  return (
    <div>
      <PageHeader title="Period grid" />

      <p className="mb-3 rounded-control border border-warning bg-warning-bg p-2 text-body text-text">
        {CHANGE_WARNING}
      </p>

      <div className="flex flex-col gap-4 lg:flex-row">
        <DaysCard days={days} onChange={setDays} />
        <PeriodsCard
          periods={periods}
          problems={problems}
          onChange={setPeriods}
          onRemove={(index) => setRemoveFor(index)}
        />
      </div>

      {dayProblem && <p className="mt-2 text-detail text-danger">{dayProblem}</p>}

      <div className="mt-4 flex flex-wrap items-center justify-between gap-2">
        <Preview periods={periods} />
        <div className="flex gap-2">
          <Button variant="secondary" disabled={!changed} onClick={discard}>
            Discard changes
          </Button>
          <Button
            variant="primary"
            disabled={!changed || !valid}
            loading={saveDays.isPending || savePeriods.isPending}
            loadingLabel="Saving…"
            onClick={save}
          >
            Save changes
          </Button>
        </div>
      </div>

      {removeFor !== null && (
        <ConfirmDialog
          open
          onClose={() => setRemoveFor(null)}
          onConfirm={() => {
            setPeriods(periods.filter((_, at) => at !== removeFor))
            setRemoveFor(null)
          }}
          title={`Remove period ${removeFor + 1}?`}
          body="It is removed when you save the grid."
          confirmLabel="Remove period"
        />
      )}

      <Dialog
        open={Boolean(stillUsed)}
        onClose={() => setStillUsed(null)}
        title="This is still in use"
        width="small"
        footer={
          <Button variant="secondary" onClick={() => setStillUsed(null)}>
            Close
          </Button>
        }
      >
        <p className="text-body text-text">{stillUsed}</p>
      </Dialog>
    </div>
  )
}
