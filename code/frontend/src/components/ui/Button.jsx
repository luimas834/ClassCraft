// The one button of the app, in the four variants of Part 7.1.
// A button that starts work shows a spinner and cannot be pressed twice.

import { forwardRef } from 'react'

import Spinner from './Spinner.jsx'
import { cn } from '../../lib/cn.js'

const VARIANTS = {
  primary: 'bg-brand-600 text-white hover:bg-brand-700 border border-transparent',
  secondary: 'bg-surface text-text border border-border hover:bg-page',
  // Danger is solid red and, by Part 7.2, lives only inside a confirm dialog.
  danger: 'bg-danger text-white hover:bg-[#991B1B] border border-transparent',
  ghost: 'bg-transparent text-text border border-transparent hover:bg-page',
}

const Button = forwardRef(function Button(
  {
    variant = 'secondary',
    type = 'button',
    loading = false,
    loadingLabel,
    icon: Icon,
    disabled = false,
    fullWidth = false,
    className,
    children,
    ...rest
  },
  ref,
) {
  return (
    <button
      ref={ref}
      type={type}
      // A loading button is disabled, so one click cannot become two saves.
      disabled={disabled || loading}
      className={cn(
        'inline-flex h-control items-center justify-center gap-2 rounded-control px-3',
        'text-body font-medium transition-colors disabled:cursor-not-allowed disabled:opacity-50',
        VARIANTS[variant],
        fullWidth && 'w-full',
        className,
      )}
      {...rest}
    >
      {loading ? <Spinner /> : Icon ? <Icon size={16} aria-hidden="true" /> : null}
      {loading && loadingLabel ? loadingLabel : children}
    </button>
  )
})

export default Button
