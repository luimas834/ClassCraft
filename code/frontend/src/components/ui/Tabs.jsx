// A row of tabs that switch what is shown below them.
// The chosen tab is marked by the brand colour and by aria-selected, so the
// colour is never the only signal.

import { cn } from '../../lib/cn.js'

export default function Tabs({ value, onChange, tabs, label }) {
  return (
    <div role="tablist" aria-label={label} className="flex gap-1 border-b border-border">
      {tabs.map((tab) => {
        const chosen = tab.value === value
        return (
          <button
            key={tab.value}
            type="button"
            role="tab"
            aria-selected={chosen}
            onClick={() => onChange(tab.value)}
            className={cn(
              '-mb-px border-b-2 px-3 py-2 text-body font-medium transition-colors',
              chosen
                ? 'border-brand-600 text-brand-700'
                : 'border-transparent text-muted hover:text-text',
            )}
          >
            {tab.label}
          </button>
        )
      })}
    </div>
  )
}
