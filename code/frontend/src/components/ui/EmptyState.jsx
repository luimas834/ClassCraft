// What a screen shows when there is nothing to show yet.
// Part 7 rule 3: never a dead end, so an empty state always carries the button
// that fills it.

import { cn } from '../../lib/cn.js'

export default function EmptyState({ icon: Icon, title, children, actions, className }) {
  return (
    <div className={cn('flex flex-col items-center gap-3 px-4 py-12 text-center', className)}>
      {Icon && <Icon size={32} className="text-muted" aria-hidden="true" />}
      <p className="text-section font-medium text-text">{title}</p>
      {children && <p className="max-w-md text-body text-muted">{children}</p>}
      {actions && <div className="mt-1 flex flex-wrap justify-center gap-2">{actions}</div>}
    </div>
  )
}
