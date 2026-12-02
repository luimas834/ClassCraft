// The add-and-edit room form of SCR-12.
//
// The one rule that needs care: a room may only belong to a group of its own
// type, because the solver treats a group as "any of these will do". Changing
// the type therefore empties a group that no longer fits.

import { useEffect } from 'react'
import { useForm } from 'react-hook-form'

import Checkbox from '../../components/ui/Checkbox.jsx'
import FormDialog from '../../components/ui/FormDialog.jsx'
import Input from '../../components/ui/Input.jsx'
import Select from '../../components/ui/Select.jsx'
import { ROOM_KINDS } from '../../lib/kinds.js'

const NO_GROUP = 'None — fixed room'

function emptyRoom() {
  return { name: '', kind: '', room_group_id: '', capacity: '', is_active: true }
}

export default function RoomForm({ open, onClose, room, groups, onSave, saving }) {
  const editing = Boolean(room)

  const {
    register,
    handleSubmit,
    reset,
    watch,
    setValue,
    setError,
    formState: { errors, isValid, isDirty },
  } = useForm({ mode: 'onBlur', defaultValues: emptyRoom() })

  const kind = watch('kind')
  const chosenGroup = watch('room_group_id')

  useEffect(() => {
    if (!open) {
      return
    }
    reset(
      room
        ? {
            name: room.name,
            kind: room.kind,
            room_group_id: room.room_group_id ? String(room.room_group_id) : '',
            capacity: room.capacity ?? '',
            is_active: room.is_active,
          }
        : emptyRoom(),
    )
  }, [open, reset, room])

  // Only the groups of the chosen type may be offered.
  const fitting = groups.filter((group) => group.kind === kind)

  // The type changed and the group that was chosen is now the wrong type.
  useEffect(() => {
    if (!chosenGroup) {
      return
    }
    const stillFits = fitting.some((group) => String(group.id) === String(chosenGroup))
    if (!stillFits) {
      setValue('room_group_id', '', { shouldValidate: true })
    }
  }, [chosenGroup, fitting, setValue])

  async function onSubmit(values) {
    try {
      await onSave({
        name: values.name.trim(),
        kind: values.kind,
        room_group_id: values.room_group_id ? Number(values.room_group_id) : null,
        capacity: values.capacity === '' ? null : Number(values.capacity),
        ...(editing ? { is_active: values.is_active } : {}),
      })
    } catch (error) {
      const fields = error.fields ?? {}
      if (fields.name) {
        setError('name', { message: fields.name })
      } else if (fields.room_group_id) {
        setError('room_group_id', { message: fields.room_group_id })
      } else if (fields.capacity) {
        setError('capacity', { message: fields.capacity })
      } else {
        setError('name', { message: error.message })
      }
    }
  }

  return (
    <FormDialog
      open={open}
      onClose={onClose}
      title={editing ? 'Edit room' : 'Add room'}
      onSubmit={handleSubmit(onSubmit)}
      canSave={isValid && !saving}
      saving={saving}
      dirty={isDirty}
    >
      <Input
        id="room-name"
        label="Name"
        required
        error={errors.name && errors.name.message}
        {...register('name', {
          required: 'Enter a room name.',
          maxLength: { value: 40, message: 'Enter a room name.' },
        })}
      />

      <Select
        id="room-kind"
        label="Type"
        required
        placeholder="Choose a type"
        options={ROOM_KINDS}
        error={errors.kind && errors.kind.message}
        {...register('kind', { required: 'Choose a type.' })}
      />

      <Select
        id="room-group"
        label="Room group"
        hint="Rooms in one group are interchangeable: a lesson may be put in any of them."
        options={[
          { value: '', label: NO_GROUP },
          ...fitting.map((group) => ({ value: String(group.id), label: group.name })),
        ]}
        error={errors.room_group_id && errors.room_group_id.message}
        {...register('room_group_id')}
      />

      <Input
        id="room-capacity"
        label="Seats"
        type="number"
        min={1}
        max={1000}
        error={errors.capacity && errors.capacity.message}
        {...register('capacity', {
          min: { value: 1, message: 'Enter a whole number from 1 to 1000.' },
          max: { value: 1000, message: 'Enter a whole number from 1 to 1000.' },
        })}
      />

      {editing && <Checkbox id="room-active" label="Active" {...register('is_active')} />}
    </FormDialog>
  )
}
