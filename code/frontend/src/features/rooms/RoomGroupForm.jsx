// The add-and-edit room-group form of SCR-12.
// Editing an existing group also offers Delete group, as the screen asks.

import { useEffect } from 'react'
import { useForm } from 'react-hook-form'

import Button from '../../components/ui/Button.jsx'
import FormDialog from '../../components/ui/FormDialog.jsx'
import Input from '../../components/ui/Input.jsx'
import Select from '../../components/ui/Select.jsx'
import { ROOM_KINDS } from '../../lib/kinds.js'

export default function RoomGroupForm({ open, onClose, group, onSave, onDelete, saving }) {
  const editing = Boolean(group && group.id)

  const {
    register,
    handleSubmit,
    reset,
    setError,
    formState: { errors, isValid, isDirty },
  } = useForm({ mode: 'onBlur', defaultValues: { name: '', kind: '' } })

  useEffect(() => {
    if (!open) {
      return
    }
    reset(editing ? { name: group.name, kind: group.kind } : { name: '', kind: '' })
  }, [editing, group, open, reset])

  async function onSubmit(values) {
    try {
      await onSave({ name: values.name.trim(), kind: values.kind })
    } catch (error) {
      const fields = error.fields ?? {}
      setError('name', { message: fields.name ?? error.message })
    }
  }

  return (
    <FormDialog
      open={open}
      onClose={onClose}
      title={editing ? 'Edit room group' : 'Add room group'}
      onSubmit={handleSubmit(onSubmit)}
      canSave={isValid && !saving}
      saving={saving}
      dirty={isDirty}
      width="small"
    >
      <Input
        id="group-name"
        label="Name"
        required
        error={errors.name && errors.name.message}
        {...register('name', {
          required: 'Enter a group name.',
          maxLength: { value: 40, message: 'Enter a group name.' },
        })}
      />

      <Select
        id="group-kind"
        label="Type"
        required
        placeholder="Choose a type"
        options={ROOM_KINDS}
        error={errors.kind && errors.kind.message}
        {...register('kind', { required: 'Choose a type.' })}
      />

      {editing && (
        <div className="border-t border-border pt-3">
          <Button variant="ghost" className="text-danger" onClick={onDelete}>
            Delete group
          </Button>
        </div>
      )}
    </FormDialog>
  )
}
