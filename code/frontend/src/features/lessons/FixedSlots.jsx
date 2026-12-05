// Pinning a card to one slot (SCR-15).
//
// Most cards are placed by the solver. A few may not move: a course whose time
// another department decides. One row per card, because a lesson held twice a
// week may have one meeting pinned and the other free.

import { useState } from 'react'
import { ChevronDown, ChevronRight } from 'lucide-react'

/** "A 2-period lesson can start only at period 1, 3 or 5." */
export function blockStartMessage(length, periods) {
  const numbers = periods.map((period) => period.number)
  const list =
    numbers.length <= 1
      ? String(numbers[0] ?? '—')
      : `${numbers.slice(0, -1).join(', ')} or ${numbers[numbers.length - 1]}`
  return `A ${length}-period lesson can start only at period ${list}.`
}

export const BOTH_OR_NEITHER = 'Choose both a day and a period.'

/** The periods a lesson of this length may begin at (rule H4). */
export function allowedStarts(periods, length) {
  if (length <= 1) {
    return periods
  }
  return periods.filter((period) => period.starts_block)
}

/** The message each row breaks, if any. */
export function checkSlots(slots) {
  return slots.map((slot) => {
    const hasDay = Boolean(slot.fixed_day_id)
    const hasPeriod = Boolean(slot.fixed_period_id)
    return hasDay !== hasPeriod ? BOTH_OR_NEITHER : null
  })
}

export function slotsAreValid(slots) {
  return checkSlots(slots).every((problem) => !problem)
}

export default function FixedSlots({ slots, days, periods, length, onChange }) {
  const [open, setOpen] = useState(slots.some((slot) => slot.fixed_day_id))
  const problems = checkSlots(slots)
  const starts = allowedStarts(days.length ? periods : [], length)

  function change(index, updates) {
    onChange(slots.map((old, at) => (at === index ? { ...old, ...updates } : old)))
  }

  return (
    <div className="flex flex-col gap-1">
      <button
        type="button"
        onClick={() => setOpen(!open)}
        aria-expanded={open}
        className="flex w-fit items-center gap-1 text-body font-medium text-text"
      >
        {open ? <ChevronDown className="h-4 w-4" /> : <ChevronRight className="h-4 w-4" />}
        Fixed time (optional)
      </button>

      {open && (
        <div className="flex flex-col gap-2 rounded-control border border-border p-2">
          {length > 1 && (
            <p className="text-detail text-muted">{blockStartMessage(length, starts)}</p>
          )}

          {slots.map((slot, index) => (
            <div key={index} className="flex flex-col gap-0.5">
              <div className="flex flex-wrap items-center gap-2">
                <span className="text-body text-text">Card {index + 1}:</span>

                <select
                  aria-label={`Card ${index + 1} day`}
                  value={slot.fixed_day_id ?? ''}
                  onChange={(event) =>
                    change(index, { fixed_day_id: event.target.value || null })
                  }
                  className="h-control rounded-control border border-border bg-surface px-2 text-body text-text"
                >
                  <option value="">—</option>
                  {days.map((day) => (
                    <option key={day.id} value={String(day.id)}>
                      {day.name}
                    </option>
                  ))}
                </select>

                <span className="text-body text-text">Starts at period</span>

                <select
                  aria-label={`Card ${index + 1} period`}
                  value={slot.fixed_period_id ?? ''}
                  onChange={(event) =>
                    change(index, { fixed_period_id: event.target.value || null })
                  }
                  className="h-control rounded-control border border-border bg-surface px-2 text-body text-text"
                >
                  <option value="">—</option>
                  {starts.map((period) => (
                    <option key={period.id} value={String(period.id)}>
                      {period.number}
                    </option>
                  ))}
                </select>

                <label className="flex items-center gap-2 text-body text-text">
                  <input
                    type="checkbox"
                    checked={slot.fixed_reason === 'external'}
                    onChange={(event) =>
                      change(index, {
                        fixed_reason: event.target.checked ? 'external' : 'committee',
                      })
                    }
                    className="h-4 w-4 rounded border-border text-brand-600"
                  />
                  Decided outside the department
                </label>
              </div>

              {problems[index] && <p className="text-detail text-danger">{problems[index]}</p>}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
