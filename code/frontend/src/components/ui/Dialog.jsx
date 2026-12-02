// A box that opens over the page and takes the keyboard with it.
// Headless UI gives us the two rules of Part 7.2 for free: the focus stays
// inside while it is open, and Esc closes it.

import {
  Dialog as HeadlessDialog,
  DialogBackdrop,
  DialogPanel,
  DialogTitle,
} from '@headlessui/react'
import { X } from 'lucide-react'

import IconButton from './IconButton.jsx'
import { cn } from '../../lib/cn.js'

const WIDTHS = {
  small: 'max-w-sm',
  medium: 'max-w-lg',
  large: 'max-w-3xl',
}

export default function Dialog({
  open,
  onClose,
  title,
  description,
  footer,
  width = 'medium',
  // Which element starts with the focus. A confirm dialog points this at
  // Cancel so Enter can never trigger the red button.
  initialFocus,
  children,
}) {
  return (
    <HeadlessDialog
      open={open}
      onClose={onClose}
      initialFocus={initialFocus}
      className="relative z-40"
    >
      <DialogBackdrop className="fixed inset-0 bg-text/40" />
      <div className="fixed inset-0 flex items-center justify-center p-4">
        <DialogPanel
          className={cn(
            'w-full rounded-control border border-border bg-surface shadow-lg',
            WIDTHS[width],
          )}
        >
          <div className="flex items-start justify-between gap-4 border-b border-border px-4 py-3">
            <div>
              <DialogTitle className="text-section font-semibold text-text">{title}</DialogTitle>
              {description && <p className="mt-1 text-body text-muted">{description}</p>}
            </div>
            <IconButton icon={X} label="Close" onClick={onClose} />
          </div>
          <div className="px-4 py-4">{children}</div>
          {footer && (
            <div className="flex justify-end gap-2 border-t border-border px-4 py-3">{footer}</div>
          )}
        </DialogPanel>
      </div>
    </HeadlessDialog>
  )
}
