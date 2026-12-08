// The rules that were written as data rather than chosen from a switch.
//
// A lesson fixed to Monday period 1 and a room reserved on Thursday are both
// rules the solver obeys, but neither has a switch: they are facts about one
// lesson or one room. They are listed here so the committee can see every
// rule in one place, and Open goes to the screen that made it.

import { DoorClosed, Pin, Users } from 'lucide-react'
import { Link } from 'react-router-dom'

import Button from '../../components/ui/Button.jsx'
import EmptyState from '../../components/ui/EmptyState.jsx'

const ICONS = {
  fixed_card: Pin,
  room_time_off: DoorClosed,
  class_time_off: Users,
}

export default function SpecificRules({ rules }) {
  if (rules.length === 0) {
    return (
      <EmptyState icon={Pin} title="No specific rules.">
        Use Add rule to fix a lesson to a slot or reserve a room.
      </EmptyState>
    )
  }

  return (
    <ul className="divide-y divide-border">
      {rules.map((rule, index) => {
        const Icon = ICONS[rule.type] ?? Pin
        return (
          // The server sends no id for these; they are read out of the data
          // each time, so the position in the list is all there is.
          <li key={`${rule.type}-${index}`} className="flex items-center gap-3 px-4 py-3">
            <Icon className="h-4 w-4 flex-shrink-0 text-muted" aria-hidden="true" />
            <div className="min-w-0 flex-1">
              <p className="text-body text-text">{rule.label}</p>
              {rule.detail && <p className="text-small text-muted">{rule.detail}</p>}
            </div>
            <Link to={rule.route}>
              <Button variant="ghost">Open</Button>
            </Link>
          </li>
        )
      })}
    </ul>
  )
}
