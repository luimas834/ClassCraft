// A turning circle shown while something is loading.
// It carries no text; the thing around it says what is happening.

import { Loader2 } from 'lucide-react'

import { cn } from '../../lib/cn.js'

export default function Spinner({ className, label = 'Loading' }) {
  return (
    <Loader2
      role="status"
      aria-label={label}
      className={cn('animate-spin', className)}
      size={16}
    />
  )
}
