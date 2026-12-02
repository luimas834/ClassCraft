// The short messages that slide in after a save or a delete.
// One Toaster sits in the app shell; screens call notify.saved(...) and never
// build a message box of their own.

import { Toaster as SonnerToaster, toast } from 'sonner'

export default function Toaster() {
  return <SonnerToaster position="bottom-right" closeButton richColors />
}

export const notify = {
  // Part 7.2: a save or a delete always answers with a short toast.
  done: (message) => toast.success(message),
  problem: (message) => toast.error(message),
}
