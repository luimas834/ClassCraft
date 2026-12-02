// The dialog every add-and-edit form sits in (Part 7.2).
//
// It owns the three rules a form must follow everywhere: Save is dead while
// something is missing or a save is running, Enter saves, and closing with
// unsaved typing asks first.

import { useState } from 'react'

import Button from './Button.jsx'
import Dialog from './Dialog.jsx'

export default function FormDialog({
  open,
  onClose,
  title,
  onSubmit,
  canSave,
  saving = false,
  dirty = false,
  saveLabel = 'Save',
  width = 'medium',
  children,
}) {
  const [askDiscard, setAskDiscard] = useState(false)

  // Esc and the close button both come here first.
  function tryToClose() {
    if (dirty && !saving) {
      setAskDiscard(true)
      return
    }
    onClose()
  }

  function discard() {
    setAskDiscard(false)
    onClose()
  }

  return (
    <>
      <Dialog
        open={open && !askDiscard}
        onClose={tryToClose}
        title={title}
        width={width}
        footer={
          <>
            <Button variant="secondary" onClick={tryToClose}>
              Cancel
            </Button>
            <Button
              // Outside the <form>, so it is pressed through the form's id.
              type="submit"
              form="form-dialog"
              variant="primary"
              disabled={!canSave}
              loading={saving}
              loadingLabel="Saving…"
            >
              {saveLabel}
            </Button>
          </>
        }
      >
        {/* A real form, so Enter sends it without a key handler of our own. */}
        <form id="form-dialog" onSubmit={onSubmit} className="flex flex-col gap-3" noValidate>
          {children}
        </form>
      </Dialog>

      <Dialog
        open={askDiscard}
        onClose={() => setAskDiscard(false)}
        title="Discard your changes?"
        width="small"
        footer={
          <>
            <Button variant="secondary" onClick={() => setAskDiscard(false)}>
              Keep editing
            </Button>
            <Button variant="danger" onClick={discard}>
              Discard
            </Button>
          </>
        }
      >
        <p className="text-body text-text">What you typed has not been saved yet.</p>
      </Dialog>
    </>
  )
}
