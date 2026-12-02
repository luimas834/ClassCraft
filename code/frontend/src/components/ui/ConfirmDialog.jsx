// The question asked before something is removed (Part 7.2).
// The title is a question, the body says what else is affected, and the red
// button repeats the verb. Cancel holds the focus, so pressing Enter by
// accident never deletes anything.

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
  return (
    <Dialog
      open={open}
      onClose={onClose}
      title={title}
      width="small"
      footer={
        <>
          {/* autoFocus keeps Enter on Cancel; the red button is reached by Tab
              or by clicking, never by habit. */}
          <Button variant="secondary" onClick={onClose} autoFocus>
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
