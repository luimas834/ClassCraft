// The question asked before something is removed (Part 7.2).
// The title is a question, the body says what else is affected, and the red
// button repeats the verb. Cancel holds the focus, so pressing Enter by
// accident never deletes anything.

import { useRef } from 'react'

import Button from './Button.jsx'
import Dialog from './Dialog.jsx'

export default function ConfirmDialog({
  open,
  onClose,
  onConfirm,
  title,
  body,
  confirmLabel,
  confirmLoading = false,
  extraAction,
}) {
  const cancelButton = useRef(null)

  return (
    <Dialog
      open={open}
      onClose={onClose}
      title={title}
      width="small"
      initialFocus={cancelButton}
      footer={
        <>
          {/* The focus starts on Cancel, so the red button is reached by Tab
              or by clicking, never by a habit press of Enter. */}
          <Button ref={cancelButton} variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          {extraAction}
          <Button
            variant="danger"
            onClick={onConfirm}
            loading={confirmLoading}
            loadingLabel="Working…"
          >
            {confirmLabel}
          </Button>
        </>
      }
    >
      <p className="text-body text-text">{body}</p>
    </Dialog>
  )
}
