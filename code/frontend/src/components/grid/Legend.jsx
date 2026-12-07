// What the icons on a card mean, written under the grid.
// Part 7.1 forbids colour as the only signal, so every mark shown on a card
// is named here in words as well.

import { AlertTriangle, FlaskConical, Lock, Pin } from 'lucide-react'

const MARKS = [
  { icon: Lock, text: 'locked' },
  { icon: Pin, text: 'fixed slot' },
  { icon: FlaskConical, text: 'lab' },
  { icon: AlertTriangle, text: 'clash' },
]

export default function Legend({ view }) {
  return (
    <p className="mt-2 flex flex-wrap items-center gap-3 text-detail text-muted">
      {MARKS.map(({ icon: Icon, text }) => (
        <span key={text} className="inline-flex items-center gap-1">
          <Icon size={14} aria-hidden="true" />
          {text}
        </span>
      ))}
      <span className="inline-flex items-center gap-1">
        <span className="rounded-sm border border-border px-1 font-semibold">A</span>
        <span className="rounded-sm border border-border px-1 font-semibold">B</span>
        alternate weeks ({view?.labels?.week_a || 'Week A'} and {view?.labels?.week_b || 'Week B'})
      </span>
    </p>
  )
}
