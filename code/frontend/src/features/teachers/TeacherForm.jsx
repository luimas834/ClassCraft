// The add-and-edit form of SCR-11.
//
// Every rule and every sentence is the one in the table of SCR-11. The same
// checks run again on the server; when it refuses, its message is put under
// the same field.

import { useEffect } from 'react'
import { useForm } from 'react-hook-form'

import Checkbox from '../../components/ui/Checkbox.jsx'
import FormDialog from '../../components/ui/FormDialog.jsx'
import Input from '../../components/ui/Input.jsx'

const CODE_SHAPE = /^[A-Za-z0-9]{1,8}$/
const EMAIL_SHAPE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

// What the fields of the API are called, so a server message finds its box.
const SERVER_FIELDS = {
  code: 'code',
  name: 'name',
  tag: 'tag',
  email: 'email',
}

function emptyTeacher() {
  return {
    code: '',
    name: '',
    tag: '',
    is_external: false,
    is_placeholder: false,
    email: '',
    is_active: true,
  }
}

export default function TeacherForm({ open, onClose, teacher, onSave, saving }) {
  const editing = Boolean(teacher)

  const {
    register,
    handleSubmit,
    reset,
    setError,
    formState: { errors, isValid, isDirty },
  } = useForm({ mode: 'onBlur', defaultValues: emptyTeacher() })

  // Opening the dialog fills it: the chosen teacher, or an empty form.
  useEffect(() => {
    if (!open) {
      return
    }
    reset(
      teacher
        ? {
            code: teacher.code,
            name: teacher.name,
            tag: teacher.tag ?? '',
            is_external: teacher.is_external,
            is_placeholder: teacher.is_placeholder,
            email: teacher.email ?? '',
            is_active: teacher.is_active,
          }
        : emptyTeacher(),
    )
  }, [open, reset, teacher])

  async function onSubmit(values) {
    try {
      await onSave({
        code: values.code.trim().toUpperCase(),
        name: values.name.trim(),
        tag: values.tag.trim() || null,
        is_external: values.is_external,
        is_placeholder: values.is_placeholder,
        email: values.email.trim() || null,
        ...(editing ? { is_active: values.is_active } : {}),
      })
    } catch (error) {
      const fields = error.fields ?? {}
      let placed = false
      Object.entries(SERVER_FIELDS).forEach(([theirs, ours]) => {
        if (fields[theirs]) {
          setError(ours, { message: fields[theirs] })
          placed = true
        }
      })
      // A 409 names no field, but the message is always about the code.
      if (!placed) {
        setError('code', { message: error.message })
      }
    }
  }

  return (
    <FormDialog
      open={open}
      onClose={onClose}
      title={editing ? 'Edit teacher' : 'Add teacher'}
      onSubmit={handleSubmit(onSubmit)}
      canSave={isValid && !saving}
      saving={saving}
      dirty={isDirty}
    >
      <Input
        id="teacher-code"
        label="Code"
        required
        // The server stores it in upper case; the box shows what was typed.
        error={errors.code && errors.code.message}
        {...register('code', {
          required: 'Enter a code.',
          pattern: { value: CODE_SHAPE, message: 'Use 1 to 8 letters or digits.' },
        })}
      />

      <Input
        id="teacher-name"
        label="Name"
        required
        error={errors.name && errors.name.message}
        {...register('name', {
          required: "Enter the teacher's name.",
          minLength: { value: 2, message: "Enter the teacher's name." },
          maxLength: { value: 100, message: "Enter the teacher's name." },
        })}
      />

      <Input
        id="teacher-tag"
        label="Tag"
        hint="A short word shown on a card when the code is not enough."
        error={errors.tag && errors.tag.message}
        {...register('tag', {
          maxLength: { value: 10, message: 'Use at most 10 characters.' },
        })}
      />

      <Checkbox
        id="teacher-external"
        label="Part-time or from another department"
        {...register('is_external')}
      />

      <Checkbox
        id="teacher-placeholder"
        label="Name not known yet"
        hint="Keeps the lessons while the department decides who teaches them."
        {...register('is_placeholder')}
      />

      <Input
        id="teacher-email"
        label="Email"
        type="email"
        error={errors.email && errors.email.message}
        {...register('email', {
          pattern: { value: EMAIL_SHAPE, message: 'This does not look like an email address.' },
        })}
      />

      {/* Only an existing teacher can be switched off. */}
      {editing && <Checkbox id="teacher-active" label="Active" {...register('is_active')} />}
    </FormDialog>
  )
}
