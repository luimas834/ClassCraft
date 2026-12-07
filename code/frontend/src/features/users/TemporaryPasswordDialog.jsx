// The one sight anybody ever gets of a new password (SCR-27).
//
// The server keeps only a hash, so this dialog is the single moment the
// password exists in readable form. It lives in the state of the component
// that opened it and goes when the dialog closes; nothing writes it to
// storage, the address bar or a query cache.

import { useState } from 'react'
import { Check, Copy } from 'lucide-react'

import Button from '../../components/ui/Button.jsx'
import Dialog from '../../components/ui/Dialog.jsx'

export default function TemporaryPasswordDialog({ open, onClose, email, password }) {
  const [copied, setCopied] = useState(false)

  async function copy() {
    try {
      await navigator.clipboard.writeText(password)
      setCopied(true)
    } catch {
      // A browser that refuses the clipboard is not an error worth a toast:
      // the password is on the screen and can be read out.
      setCopied(false)
    }
  }

  function close() {
    setCopied(false)
    onClose()
  }

  return (
    <Dialog
      open={open}
      onClose={close}
      title="Temporary password"
      width="small"
      footer={
        <Button variant="primary" onClick={close}>
          Done
        </Button>
      }
    >
      <div className="flex flex-col gap-3">
        <p className="text-body text-text">{email}</p>

        <div className="flex items-center gap-2">
          <code className="flex-1 rounded-md border border-border bg-surface-2 px-3 py-2 text-lg tabular tracking-wide">
            {password}
          </code>
          <Button
            variant="secondary"
            icon={copied ? Check : Copy}
            onClick={copy}
            aria-label="Copy the password"
          >
            {copied ? 'Copied' : 'Copy'}
          </Button>
        </div>

        <p className="text-small text-muted">
          Give this password to the user. It is shown only once. They will choose their own
          password at first sign-in.
        </p>
      </div>
    </Dialog>
  )
}
