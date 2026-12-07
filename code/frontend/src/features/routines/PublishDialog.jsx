// "Publish Routine v5?" — the last step of the main flow (SCR-22, SCR-23).
//
// It names the version that will be archived and repeats the two checks that
// had to pass, so nobody publishes a routine by accident.

import { Check } from 'lucide-react'

import { usePublishRoutine, useRoutines } from '../../api/routines.js'
import Button from '../../components/ui/Button.jsx'
import Dialog from '../../components/ui/Dialog.jsx'
import { notify } from '../../components/ui/Toaster.jsx'

export default function PublishDialog({ routine, onClose, onPublished }) {
  const publish = usePublishRoutine()
  const routines = useRoutines()

  const current = (routines.data ?? []).find((one) => one.status === 'published')
  const cards = routine.cards ?? null

  async function send() {
    try {
      await publish.mutateAsync({ id: routine.id })
      onClose()
      if (onPublished) {
        onPublished()
      }
      notify.done(`${routine.name} is published`)
    } catch (problem) {
      onClose()
      // The server checks again, so a routine that went wrong between the
      // button being enabled and the press lands here.
      notify.problem(
        problem.code === 'has_problems'
          ? 'This routine still has problems.'
          : 'Could not publish. Try again.',
      )
    }
  }

  return (
    <Dialog
      open
      onClose={onClose}
      title={`Publish ${routine.name}?`}
      footer={
        <>
          <Button variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button variant="primary" loading={publish.isPending} loadingLabel="Publishing…" onClick={send}>
            Publish
          </Button>
        </>
      }
    >
      <p className="text-body text-text">
        Everyone will see this routine on the public page.
        {current && current.id !== routine.id
          ? ` The current published routine (${current.name}) will move to the archive.`
          : ''}
      </p>

      <ul className="mt-3 space-y-1 text-body text-success">
        <li className="flex items-center gap-2">
          <Check size={16} aria-hidden="true" />
          {cards === null ? 'All cards are placed' : `All ${cards} cards are placed`}
        </li>
        <li className="flex items-center gap-2">
          <Check size={16} aria-hidden="true" />
          No problems
        </li>
      </ul>
    </Dialog>
  )
}
