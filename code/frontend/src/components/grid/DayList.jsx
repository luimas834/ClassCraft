// The routine on a phone (Part 7.9).
//
// Six columns of a grid cannot be read on a 360 px screen, so below 768 px
// the week becomes one day at a time: a row of day tabs, then the lessons of
// that day as full-width cards in time order. Swiping sideways changes day.

import { useRef, useState } from 'react'

import { cardLines, layOutDay } from './layout.js'
import { cn } from '../../lib/cn.js'

// How far a finger has to travel before it counts as a swipe and not a tap.
const SWIPE_DISTANCE = 50

/** The lessons of one day, earliest first. */
export function lessonsOfDay(view, cards, day, week) {
  const periods = view.periods ?? []
  return layOutDay(cards, day, periods, week).sort((one, two) => {
    if (one.columnStart !== two.columnStart) {
      return one.columnStart - two.columnStart
    }
    return one.lane - two.lane
  })
}

/** Which day a phone should open on: today, or the first day of the week. */
export function todayIndex(days, now = new Date()) {
  const name = now.toLocaleDateString('en-GB', { weekday: 'long' })
  const found = (days ?? []).findIndex((day) => day.name === name)
  return found >= 0 ? found : 0
}

export default function DayList({ view, cards, viewKind, week = 'both' }) {
  const days = view.days ?? []
  const [chosen, setChosen] = useState(() => todayIndex(days))
  const startedAt = useRef(null)

  if (days.length === 0) {
    return null
  }

  const day = days[Math.min(chosen, days.length - 1)]
  const lessons = lessonsOfDay(view, cards, day, week)

  function move(by) {
    setChosen((before) => Math.max(0, Math.min(days.length - 1, before + by)))
  }

  return (
    <div
      onTouchStart={(event) => {
        startedAt.current = event.changedTouches[0].clientX
      }}
      onTouchEnd={(event) => {
        if (startedAt.current === null) {
          return
        }
        const travelled = event.changedTouches[0].clientX - startedAt.current
        if (Math.abs(travelled) > SWIPE_DISTANCE) {
          move(travelled < 0 ? 1 : -1)
        }
        startedAt.current = null
      }}
    >
      <div role="tablist" aria-label="Day" className="flex gap-1 overflow-x-auto pb-2">
        {days.map((one, index) => (
          <button
            key={one.id}
            type="button"
            role="tab"
            aria-selected={index === chosen}
            onClick={() => setChosen(index)}
            className={cn(
              'shrink-0 rounded-control px-3 py-1 text-body font-medium',
              index === chosen ? 'bg-brand-50 text-brand-700' : 'text-muted hover:bg-page',
            )}
          >
            {one.short_name}
          </button>
        ))}
      </div>

      {lessons.length === 0 ? (
        <p className="rounded-control border border-border bg-surface px-3 py-6 text-center text-body text-muted">
          Nothing on {day.name}.
        </p>
      ) : (
        <ul className="flex flex-col gap-2">
          {lessons.map((placed) => {
            const [first, second] = cardLines(view, placed.card, viewKind)
            const periods = view.periods ?? []
            const start = periods.find((one) => one.id === placed.card.placement.period_id)
            const last = periods[
              Math.min(
                periods.indexOf(start) + (placed.card.length ?? 1) - 1,
                periods.length - 1,
              )
            ]

            return (
              <li
                key={placed.card.card_id}
                className="rounded-control border border-border bg-surface p-3"
              >
                <p className="tabular text-detail text-muted">
                  {start ? `${start.start}–${last.end}` : ''}
                </p>
                <p className="flex items-center gap-2 text-body font-semibold text-text">
                  {first}
                  {placed.card.weeks !== 'all' && (
                    <span className="rounded-sm border border-border px-1 text-detail">
                      {placed.card.weeks}
                    </span>
                  )}
                </p>
                {second && <p className="text-body text-muted">{second}</p>}
                {placed.card.course.title && (
                  <p className="text-detail text-muted">{placed.card.course.title}</p>
                )}
              </li>
            )
          })}
        </ul>
      )}
    </div>
  )
}
