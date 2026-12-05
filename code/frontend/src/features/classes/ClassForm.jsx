// The add-and-edit class form of SCR-13.
//
// The divisions editor is part of this form, not a screen of its own: a
// division only means something as part of a class, and saving them together
// is what keeps the groups and their lessons consistent.

import { useEffect, useState } from 'react'
import { useForm } from 'react-hook-form'

import DivisionsEditor, { divisionsAreValid } from './DivisionsEditor.jsx'
import FormDialog from '../../components/ui/FormDialog.jsx'
import Input from '../../components/ui/Input.jsx'
import SegmentedControl from '../../components/ui/SegmentedControl.jsx'
import Field from '../../components/ui/Field.jsx'
import { CLASS_KINDS } from '../../lib/kinds.js'

const SIZE_RULE = 'Enter a whole number from 1 to 500.'

function emptyClass() {
  return { code: '', name: '', kind: '', size: '' }
}

/** The divisions of a class in the shape the editor works with. */
function divisionsOf(klass) {
  if (!klass || !klass.divisions) {
    return []
  }
  return klass.divisions.map((division) => ({
    id: division.id,
    name: division.name,
    groups: division.groups.map((group) => ({
      id: group.id,
      name: group.name,
      size: group.size ?? '',
    })),
  }))
}

export default function ClassForm({ open, onClose, klass, onSave, saving }) {
  const editing = Boolean(klass && klass.id)

  const {
    register,
    handleSubmit,
    reset,
    watch,
    setValue,
    setError,
    formState: { errors, isValid, isDirty },
  } = useForm({ mode: 'onBlur', defaultValues: emptyClass() })

  const [divisions, setDivisions] = useState([])
  // Set when the server refuses to remove a group that lessons still use.
  const [groupsInUse, setGroupsInUse] = useState({})
  const [divisionsTouched, setDivisionsTouched] = useState(false)

  const kind = watch('kind')

  useEffect(() => {
    if (!open) {
      return
    }
    reset(
      editing
        ? { code: klass.code, name: klass.name, kind: klass.kind, size: klass.size ?? '' }
        : emptyClass(),
    )
    setDivisions(divisionsOf(klass))
    setGroupsInUse({})
    setDivisionsTouched(false)
  }, [editing, klass, open, reset])

  function changeDivisions(next) {
    setDivisions(next)
    setDivisionsTouched(true)
    setGroupsInUse({})
  }

  async function onSubmit(values) {
    try {
      await onSave({
        code: values.code.trim(),
        name: values.name.trim(),
        kind: values.kind,
        size: values.size === '' ? null : Number(values.size),
        divisions: divisions.map((division) => ({
          id: division.id,
          name: division.name,
          groups: division.groups.map((group) => ({
            id: group.id,
            name: group.name.trim(),
            size: group.size === '' ? null : Number(group.size),
          })),
        })),
      })
    } catch (error) {
      const fields = error.fields ?? {}
      // The server names the group it cannot let go of, so the chip can say so.
      if (error.code === 'in_use' && error.group_id) {
        setGroupsInUse({ [error.group_id]: error.message })
        return
      }
      if (fields.code) {
        setError('code', { message: fields.code })
      } else if (fields.name) {
        setError('name', { message: fields.name })
      } else if (fields.size) {
        setError('size', { message: fields.size })
      } else {
        setError('code', { message: error.message })
      }
    }
  }

  const divisionsUsable = divisionsAreValid(divisions)

  return (
    <FormDialog
      open={open}
      onClose={onClose}
      title={editing ? 'Edit class' : 'Add class'}
      onSubmit={handleSubmit(onSubmit)}
      canSave={isValid && divisionsUsable && !saving}
      saving={saving}
      dirty={isDirty || divisionsTouched}
      width="large"
    >
      <Input
        id="class-code"
        label="Code"
        required
        error={errors.code && errors.code.message}
        {...register('code', {
          required: 'Enter a code.',
          maxLength: { value: 20, message: 'Use at most 20 characters.' },
        })}
      />

      <Input
        id="class-name"
        label="Name"
        required
        error={errors.name && errors.name.message}
        {...register('name', {
          required: 'Enter a name.',
          minLength: { value: 2, message: 'Enter a name.' },
          maxLength: { value: 100, message: 'Use at most 100 characters.' },
        })}
      />

      {/* Registered by hand, because the three joined buttons are not an input. */}
      <input type="hidden" {...register('kind', { required: 'Choose a kind.' })} />
      <Field id="class-kind" label="Kind" required error={errors.kind && errors.kind.message}>
        {() => (
          <SegmentedControl
            label="Kind"
            value={kind}
            onChange={(value) => setValue('kind', value, { shouldValidate: true, shouldDirty: true })}
            options={CLASS_KINDS}
          />
        )}
      </Field>

      <Input
        id="class-size"
        label="Students"
        type="number"
        min={1}
        max={500}
        error={errors.size && errors.size.message}
        {...register('size', {
          min: { value: 1, message: SIZE_RULE },
          max: { value: 500, message: SIZE_RULE },
        })}
      />

      <DivisionsEditor divisions={divisions} onChange={changeDivisions} inUse={groupsInUse} />
    </FormDialog>
  )
}
