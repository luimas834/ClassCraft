// A sliding switch for turning something on or off at once, with no Save.
// Rules on the Rules screen use it; a form uses Checkbox instead.

import { Switch as HeadlessSwitch } from '@headlessui/react'

import { cn } from '../../lib/cn.js'

export default function Switch({ checked, onChange, label, disabled = false }) {
  return (
    <HeadlessSwitch
      checked={checked}
      onChange={onChange}
      disabled={disabled}
      aria-label={label}
      className={cn(
        'relative inline-flex h-5 w-9 flex-shrink-0 items-center rounded-full transition-colors',
        checked ? 'bg-brand-600' : 'bg-border',
        disabled && 'cursor-not-allowed opacity-50',
      )}
    >
      <span
        aria-hidden="true"
        className={cn(
          'inline-block h-4 w-4 transform rounded-full bg-surface transition-transform',
          checked ? 'translate-x-4' : 'translate-x-0.5',
        )}
      />
    </HeadlessSwitch>
  )
}
