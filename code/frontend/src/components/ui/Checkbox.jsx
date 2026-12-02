// A box with a label beside it, for a yes-or-no answer inside a form.

import { cn } from '../../lib/cn.js'

export default function Checkbox({ id, label, hint, className, ...rest }) {
  return (
    <div className={cn('flex items-start gap-2', className)}>
      <input
        id={id}
        type="checkbox"
        className="mt-0.5 h-4 w-4 rounded border-border text-brand-600"
        {...rest}
      />
      <div className="flex flex-col">
        <label htmlFor={id} className="text-body text-text">
          {label}
        </label>
        {hint && <span className="text-detail text-muted">{hint}</span>}
      </div>
    </div>
  )
}
