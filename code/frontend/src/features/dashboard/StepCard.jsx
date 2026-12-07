// One step of the dashboard checklist (SCR-10).
//
// The first step that is not done is open with a green button; the rest are
// folded away but can be opened. The state icon is never the only signal:
// the word "done", "to do" or "needs attention" is read out beside it.

import { AlertTriangle, Check, Circle } from 'lucide-react'

import { cn } from '../../lib/cn.js'

const STATES = {
  done: { icon: Check, tone: 'text-success', word: 'done' },
  todo: { icon: Circle, tone: 'text-muted', word: 'to do' },
  attention: { icon: AlertTriangle, tone: 'text-warning', word: 'needs attention' },
}

export default function StepCard({ step, number, open, primary, onToggle, children }) {
  const state = STATES[step.state] ?? STATES.todo
  const Icon = state.icon

  return (
    <li className="border-b border-border last:border-b-0">
      <button
        type="button"
        onClick={onToggle}
        aria-expanded={open}
        className="flex w-full items-center gap-2 px-3 py-2 text-left hover:bg-page"
      >
        <Icon size={18} className={state.tone} aria-hidden="true" />
        <span className="sr-only">{state.word}:</span>
        <span className="tabular text-body text-muted">{number}</span>
        <span className={cn('text-body', open ? 'font-medium text-text' : 'text-text')}>
          {step.title}
        </span>
        <span className="ml-auto text-detail text-muted">{step.hint}</span>
      </button>

      {open && <div className="px-3 pb-3 pl-11">{children}</div>}

      {!open && primary && <span className="sr-only">This is the next step.</span>}
    </li>
  )
}
