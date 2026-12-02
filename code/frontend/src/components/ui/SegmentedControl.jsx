// A row of joined buttons where exactly one is chosen, used for the grid's
// Class / Teacher / Room view and for Week A / Week B.

import { cn } from '../../lib/cn.js'

export default function SegmentedControl({ value, onChange, options, label }) {
  return (
    <div
      role="radiogroup"
      aria-label={label}
      className="inline-flex rounded-control border border-border bg-surface p-0.5"
    >
      {options.map((option) => {
        const chosen = option.value === value
        return (
          <button
            key={option.value}
            type="button"
            role="radio"
            aria-checked={chosen}
            onClick={() => onChange(option.value)}
            className={cn(
              'rounded-[6px] px-3 py-1 text-body font-medium transition-colors',
              chosen ? 'bg-brand-50 text-brand-700' : 'text-muted hover:text-text',
            )}
          >
            {option.label}
          </button>
        )
      })}
    </div>
  )
}
