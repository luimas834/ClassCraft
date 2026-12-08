// The add-and-edit form of SCR-27.
//
// Choosing Teacher brings up the list of teachers who have no account yet;
// picking one fills in the name and the email, because the teacher record
// already holds both and typing them again only invites a mismatch.

import { useEffect } from 'react'
import { useForm } from 'react-hook-form'

import Checkbox from '../../components/ui/Checkbox.jsx'
import FormDialog from '../../components/ui/FormDialog.jsx'
import Input from '../../components/ui/Input.jsx'
import Select from '../../components/ui/Select.jsx'

const EMAIL_SHAPE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

const ROLE_CHOICES = [
  { value: 'committee', label: 'Committee member' },
  { value: 'teacher', label: 'Teacher' },
]

// What the fields of the API are called, so a server message finds its box.
const SERVER_FIELDS = {
  email: 'email',
  full_name: 'full_name',
  role: 'role',
  teacher_id: 'teacher_id',
}

function emptyUser() {
  return { role: 'committee', teacher_id: '', full_name: '', email: '', is_active: true }
}

export default function UserForm({
  open,
  onClose,
  user,
  teachers = [],
  chosenTeacherId,
  onSave,
  saving,
}) {
  const editing = Boolean(user)

  const {
    register,
    handleSubmit,
    reset,
    setError,
    setValue,
    watch,
    formState: { errors, isValid, isDirty },
  } = useForm({ mode: 'onBlur', defaultValues: emptyUser() })

  const role = watch('role')
  const teacherId = watch('teacher_id')

  // Opening the dialog fills it: the chosen account, a teacher the Teachers
  // screen sent us here for, or an empty form.
  useEffect(() => {
    if (!open) {
      return
    }
    if (user) {
      reset({
        role: user.role,
        teacher_id: user.teacher ? String(user.teacher.id) : '',
        full_name: user.full_name,
        email: user.email,
        is_active: user.is_active,
      })
      return
    }
    reset({
      ...emptyUser(),
      ...(chosenTeacherId ? { role: 'teacher', teacher_id: String(chosenTeacherId) } : {}),
    })
  }, [chosenTeacherId, open, reset, user])

  // Picking a teacher fills the name and the email from their record.
  useEffect(() => {
    if (editing || role !== 'teacher' || !teacherId) {
      return
    }
    const teacher = teachers.find((one) => String(one.id) === String(teacherId))
    if (!teacher) {
      return
    }
    setValue('full_name', teacher.name, { shouldValidate: true })
    setValue('email', teacher.email ?? '', { shouldValidate: true })
  }, [editing, role, setValue, teacherId, teachers])

  async function onSubmit(values) {
    try {
      if (editing) {
        await onSave({
          full_name: values.full_name.trim(),
          email: values.email.trim().toLowerCase(),
          is_active: values.is_active,
        })
        return
      }
      await onSave({
        role: values.role,
        teacher_id: values.role === 'teacher' ? Number(values.teacher_id) : null,
        full_name: values.full_name.trim(),
        email: values.email.trim().toLowerCase(),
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
      // A 409 names no field, and both of its causes are about the email or
      // the teacher, so the message goes where the person can act on it.
      if (!placed) {
        setError(error.message.includes('teacher') ? 'teacher_id' : 'email', {
          message: error.message,
        })
      }
    }
  }

  const teacherChoices = teachers.map((one) => ({
    value: String(one.id),
    label: `${one.code} — ${one.name}`,
  }))

  return (
    <FormDialog
      open={open}
      onClose={onClose}
      title={editing ? 'Edit user' : 'Add user'}
      onSubmit={handleSubmit(onSubmit)}
      canSave={isValid && !saving}
      saving={saving}
      dirty={isDirty}
    >
      {/* The role decides what an account is and cannot change afterwards:
          a teacher account is tied to one teacher record. */}
      {!editing && (
        <Select
          id="user-role"
          label="Role"
          required
          options={ROLE_CHOICES}
          error={errors.role && errors.role.message}
          {...register('role', { required: 'Choose a role.' })}
        />
      )}

      {!editing && role === 'teacher' && (
        <Select
          id="user-teacher"
          label="Teacher"
          required
          placeholder="Choose a teacher"
          options={teacherChoices}
          hint={
            teacherChoices.length === 0
              ? 'Every teacher already has an account.'
              : 'Only teachers without an account are listed.'
          }
          error={errors.teacher_id && errors.teacher_id.message}
          {...register('teacher_id', {
            required: 'Choose the teacher this account is for.',
          })}
        />
      )}

      <Input
        id="user-name"
        label="Full name"
        required
        error={errors.full_name && errors.full_name.message}
        {...register('full_name', {
          required: 'Enter the full name.',
          minLength: { value: 2, message: 'Enter the full name.' },
          maxLength: { value: 100, message: 'Enter the full name.' },
        })}
      />

      <Input
        id="user-email"
        label="Email"
        type="email"
        required
        error={errors.email && errors.email.message}
        {...register('email', {
          required: 'Enter an email address.',
          pattern: { value: EMAIL_SHAPE, message: 'Enter an email address.' },
        })}
      />

      {editing && <Checkbox id="user-active" label="Active" {...register('is_active')} />}
    </FormDialog>
  )
}
