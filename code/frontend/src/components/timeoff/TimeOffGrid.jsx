// The paintable week: rows are days, columns are periods (SCR-17).
//
// The same component serves a teacher, a room and a class, and later the
// teacher's own page, because the painting is identical everywhere; only which
// states are allowed differs. A teacher has three (available, unavailable,
// preferred); a room and a class have two.
//
// Only the cells that are not "available" are kept, so an empty grid is an
// empty list and a week with nothing marked costs nothing to store.

import { useEffect, useRef, useState } from 'react'

import SegmentedControl from '../ui/SegmentedControl.jsx'
import { cn } from '../../lib/cn.js'

export const AVAILABLE = 'available'
export const UNAVAILABLE = 'unavailable'
export const PREFERRED = 'preferred'

export const BRUSHES = [
  { value: AVAILABLE, label: 'Available' },
  { value: UNAVAILABLE, label: 'Unavailable' },
  { value: PREFERRED, label: 'Preferred' },
]

// How each state looks. Part 7.1 forbids colour as the only signal, so an
// unavailable cell also carries a cross and a preferred one a star.
const LOOKS = {
  [AVAILABLE]: 'bg-surface text-muted',
  [UNAVAILABLE]: 'bg-danger-bg text-danger',
  [PREFERRED]: 'bg-success-bg text-success',
}

const MARKS = {
  [AVAILABLE]: '',
  [UNAVAILABLE]: '×',
  [PREFERRED]: '★',
}

/** The key one cell is stored under. */
export function cellKey(dayId, periodId) {
  return `${dayId}:${periodId}`
}

/** The saved cells of the API as the map this component works with. */
export function cellsToMap(cells) {
  const map = {}
  cells.forEach((cell) => {
    map[cellKey(cell.day_id, cell.period_id)] = cell.status
  })
  return map
}

/** The map back as the list the API stores: only what is not available. */
export function mapToCells(map, reason = null) {
  return Object.entries(map)
    .filter(([, status]) => status === UNAVAILABLE || status === PREFERRED)
    .map(([key, status]) => {
      const [dayId, periodId] = key.split(':')
      return {
        day_id: Number(dayId),
        period_id: Number(periodId),
        status,
        reason: status === UNAVAILABLE ? reason : null,
      }
    })
}

export default function TimeOffGrid({
  value,
  onChange,
  days,
  periods,
  allowPreferred = true,
  readOnly = false,
}) {
  const [brush, setBrush] = useState(UNAVAILABLE)
  // True while the mouse is down, so dragging across cells keeps painting.
  const painting = useRef(false)

  const brushes = allowPreferred ? BRUSHES : BRUSHES.filter((one) => one.value !== PREFERRED)

  // A room or a class has no "Preferred", so a brush left over from the
  // Teachers tab must not stay selected.
  useEffect(() => {
    if (!allowPreferred && brush === PREFERRED) {
      setBrush(UNAVAILABLE)
    }
  }, [allowPreferred, brush])

  useEffect(() => {
    function stop() {
      painting.current = false
    }
    window.addEventListener('mouseup', stop)
    return () => window.removeEventListener('mouseup', stop)
  }, [])

  function paint(keys) {
    if (readOnly) {
      return
    }
    const next = { ...value }
    keys.forEach((key) => {
      if (brush === AVAILABLE) {
        delete next[key]
      } else {
        next[key] = brush
      }
    })
    onChange(next)
  }

  function statusOf(dayId, periodId) {
    return value[cellKey(dayId, periodId)] ?? AVAILABLE
  }

  return (
    <div className="flex flex-col gap-2">
      {!readOnly && (
        <div className="flex items-center gap-2">
          <span className="text-body text-text">Brush:</span>
          <SegmentedControl label="Brush" value={brush} onChange={setBrush} options={brushes} />
        </div>
      )}

      <div className="overflow-x-auto">
        <table className="border-separate border-spacing-0.5 text-body">
          <caption className="sr-only">
            The week: a row for each day and a column for each period
          </caption>
          <thead>
            <tr>
              <th scope="col">
                <span className="sr-only">Day</span>
              </th>
              {periods.map((period) => (
                <th key={period.id} scope="col">
                  <button
                    type="button"
                    disabled={readOnly}
                    aria-label={`Paint period ${period.number}`}
                    onClick={() =>
                      paint(days.map((day) => cellKey(day.id, period.id)))
                    }
                    className="tabular w-10 rounded-control px-1 py-0.5 text-detail text-muted hover:bg-page"
                  >
                    {period.number}
                  </button>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {days.map((day) => (
              <tr key={day.id}>
                <th scope="row" className="text-left">
                  <button
                    type="button"
                    disabled={readOnly}
                    aria-label={`Paint ${day.name}`}
                    onClick={() =>
                      paint(periods.map((period) => cellKey(day.id, period.id)))
                    }
                    className="rounded-control px-1 py-0.5 text-body font-medium text-text hover:bg-page"
                  >
                    {day.short_name}
                  </button>
                </th>

                {periods.map((period) => {
                  const status = statusOf(day.id, period.id)
                  return (
                    <td key={period.id}>
                      <button
                        type="button"
                        disabled={readOnly}
                        aria-label={`${day.name}, period ${period.number}`}
                        // The state is in the name as well, so a screen reader
                        // and a keyboard user get what the colour shows.
                        aria-pressed={status !== AVAILABLE}
                        title={status}
                        onMouseDown={() => {
                          painting.current = true
                          paint([cellKey(day.id, period.id)])
                        }}
                        onMouseEnter={() => {
                          if (painting.current) {
                            paint([cellKey(day.id, period.id)])
                          }
                        }}
                        className={cn(
                          'h-8 w-10 rounded-control border border-border text-detail',
                          LOOKS[status],
                          readOnly && 'cursor-default',
                        )}
                      >
                        <span aria-hidden="true">{MARKS[status]}</span>
                        <span className="sr-only">{status}</span>
                      </button>
                    </td>
                  )
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
