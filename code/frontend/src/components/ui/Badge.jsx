// A small coloured chip for a state word: "External", "Active", "Draft".
// The tone decides the colour; the word is always there as well, because
// Part 7.1 forbids colour as the only signal.

import { cn } from '../../lib/cn.js'

const TONES = {
  neutral: 'bg-page text-muted border-border',
  success: 'bg-success-bg text-success border-success-bg',
  warning: 'bg-warning-bg text-warning border-warning-bg',
  danger: 'bg-danger-bg text-danger border-danger-bg',
  info: 'bg-info-bg text-info border-info-bg',
}

export default function Badge({ tone = 'neutral', icon: Icon, children, className }) {
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-detail font-medium',
        TONES[tone],
        className,
      )}
    >
      {Icon && <Icon size={12} aria-hidden="true" />}
      {children}
    </span>
  )
}
