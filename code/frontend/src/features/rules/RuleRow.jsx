// One switchable rule, with its sentence and its own save.
//
// There is no Save button on this screen: flipping the switch is the save.
// So the row has to say what happened. A tick appears for a moment when the
// server agreed, and the switch goes back where it was if it did not.

import { useEffect, useState } from 'react'
import { Check } from 'lucide-react'

import Switch from '../../components/ui/Switch.jsx'

// Long enough to notice, short enough not to linger.
const TICK_SECONDS = 2000

export default function RuleRow({ rule, onToggle, note }) {
  const [saved, setSaved] = useState(false)

  useEffect(() => {
    if (!saved) {
      return undefined
    }
    const timer = setTimeout(() => setSaved(false), TICK_SECONDS)
    return () => clearTimeout(timer)
  }, [saved])

  async function toggle(next) {
    const worked = await onToggle(next)
    if (worked) {
      setSaved(true)
    }
  }

  return (
    <div className="flex items-start gap-3 border-b border-border px-4 py-3 last:border-b-0">
      <div className="pt-0.5">
        <Switch checked={rule.enabled} onChange={toggle} label={rule.title} />
      </div>

      <div className="min-w-0 flex-1">
        <div className="flex items-center gap-2">
          <p className="text-body font-medium text-text">{rule.title}</p>
          {saved && (
            <span className="flex items-center gap-1 text-small text-success">
              <Check className="h-3.5 w-3.5" aria-hidden="true" />
              Saved
            </span>
          )}
        </div>
        <p className="text-small text-muted">{rule.description}</p>
        {note && <p className="mt-1 text-small text-warning">{note}</p>}
      </div>
    </div>
  )
}
