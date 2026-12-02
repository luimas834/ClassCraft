// A button that shows only an icon.
// Part 7.1 asks for an aria-label and a tooltip on every one of them, so the
// label is a required prop and is used for both.

import Tooltip from './Tooltip.jsx'
import { cn } from '../../lib/cn.js'

export default function IconButton({
  icon: Icon,
  label,
  onClick,
  type = 'button',
  disabled = false,
  className,
  ...rest
}) {
  return (
    <Tooltip text={label}>
      <button
        type={type}
        aria-label={label}
        onClick={onClick}
        disabled={disabled}
        className={cn(
          'inline-flex h-control w-control items-center justify-center rounded-control',
          'text-muted transition-colors hover:bg-page hover:text-text',
          'disabled:cursor-not-allowed disabled:opacity-50',
          className,
        )}
        {...rest}
      >
        <Icon size={16} aria-hidden="true" />
      </button>
    </Tooltip>
  )
}
