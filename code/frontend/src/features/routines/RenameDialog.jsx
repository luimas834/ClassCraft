// The one-field dialog that renames a routine (SCR-23).

import { useState } from 'react'

import { useRenameRoutine } from '../../api/routines.js'
import FormDialog from '../../components/ui/FormDialog.jsx'
import Input from '../../components/ui/Input.jsx'
import { notify } from '../../components/ui/Toaster.jsx'

const LONGEST_NAME = 60

export default function RenameDialog({ routine, onClose }) {
  const [name, setName] = useState(routine.name)
  const rename = useRenameRoutine()

  const tooLong = name.length > LONGEST_NAME
  const empty = name.trim().length === 0

  async function save(event) {
    event.preventDefault()
    await rename.mutateAsync({ id: routine.id, name: name.trim() })
    onClose()
    notify.done('Routine saved')
  }

  return (
    <FormDialog
      open
      onClose={onClose}
      title="Rename routine"
      onSubmit={save}
      canSave={!empty && !tooLong && !rename.isPending}
      saving={rename.isPending}
      dirty={name !== routine.name}
      width="small"
    >
      <Input
        id="routine-name"
        label="Name"
        required
        value={name}
        onChange={(event) => setName(event.target.value)}
        error={empty ? 'Enter a name.' : tooLong ? `Use at most ${LONGEST_NAME} characters.` : null}
      />
    </FormDialog>
  )
}
