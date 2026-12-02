// The add-and-edit course form of SCR-14.
//
// The colour is the only unusual field: "Automatic" means the colour is worked
// out from the course code, so a course looks the same on every screen without
// anyone choosing anything.

import { useEffect } from 'react'
import { useForm } from 'react-hook-form'
import { Check } from 'lucide-react'

import FormDialog from '../../components/ui/FormDialog.jsx'
import Input from '../../components/ui/Input.jsx'
import Select from '../../components/ui/Select.jsx'
import { cn } from '../../lib/cn.js'
import { colourIndexFor, courseColours } from '../../lib/colours.js'
import { COURSE_KINDS } from '../../lib/kinds.js'

const AUTOMATIC = ''

function emptyCourse() {
  return { code: '', title: '', kind: '', colour: AUTOMATIC }
}

// The row of swatches plus the Automatic choice.
function ColourPicker({ value, onChange, code }) {
  const automaticIndex = colourIndexFor(code)

  return (
    <div className="flex flex-col gap-1">
      <span className="text-body font-medium text-text">Colour</span>
      <div className="flex flex-wrap items-center gap-1">
        <button
          type="button"
          onClick={() => onChange(AUTOMATIC)}
          aria-pressed={value === AUTOMATIC}
          className={cn(
            'flex h-control items-center gap-1 rounded-control border px-2 text-body',
            value === AUTOMATIC ? 'border-brand-600 bg-brand-50 text-brand-700' : 'border-border',
          )}
        >
          <span
            aria-hidden="true"
            className="h-4 w-4 rounded border-l-4"
            style={{
              backgroundColor: courseColours[automaticIndex].background,
              borderLeftColor: courseColours[automaticIndex].border,
            }}
          />
          Automatic
        </button>

        {courseColours.map((colour, index) => (
          <button
            key={index}
            type="button"
            onClick={() => onChange(String(index))}
            aria-label={`Colour ${index}`}
            aria-pressed={value === String(index)}
            className={cn(
              'flex h-7 w-7 items-center justify-center rounded border-l-4',
              value === String(index) && 'ring-2 ring-brand-600 ring-offset-1',
            )}
            style={{ backgroundColor: colour.background, borderLeftColor: colour.border }}
          >
            {value === String(index) && <Check size={14} aria-hidden="true" className="text-text" />}
          </button>
        ))}
      </div>
    </div>
  )
}

export default function CourseForm({ open, onClose, course, onSave, saving }) {
  const editing = Boolean(course)

  const {
    register,
    handleSubmit,
    reset,
    watch,
    setValue,
    setError,
    formState: { errors, isValid, isDirty },
  } = useForm({ mode: 'onBlur', defaultValues: emptyCourse() })

  const code = watch('code')
  const colour = watch('colour')

  useEffect(() => {
    if (!open) {
      return
    }
    reset(
      course
        ? {
            code: course.code,
            title: course.title ?? '',
            kind: course.kind,
            colour: course.colour === null || course.colour === undefined ? AUTOMATIC : String(course.colour),
          }
        : emptyCourse(),
    )
  }, [course, open, reset])

  async function onSubmit(values) {
    try {
      await onSave({
        code: values.code.trim(),
        title: values.title.trim() || null,
        kind: values.kind,
        // Automatic is stored as "no colour chosen".
        colour: values.colour === AUTOMATIC ? null : Number(values.colour),
      })
    } catch (error) {
      const fields = error.fields ?? {}
      if (fields.title) {
        setError('title', { message: fields.title })
      } else {
        setError('code', { message: fields.code ?? error.message })
      }
    }
  }

  return (
    <FormDialog
      open={open}
      onClose={onClose}
      title={editing ? 'Edit course' : 'Add course'}
      onSubmit={handleSubmit(onSubmit)}
      canSave={isValid && !saving}
      saving={saving}
      dirty={isDirty}
    >
      <Input
        id="course-code"
        label="Code"
        required
        error={errors.code && errors.code.message}
        {...register('code', {
          required: 'Enter a course code.',
          maxLength: { value: 30, message: 'Enter a course code.' },
        })}
      />

      <Input
        id="course-title"
        label="Title"
        error={errors.title && errors.title.message}
        {...register('title', {
          maxLength: { value: 120, message: 'Use at most 120 characters.' },
        })}
      />

      <Select
        id="course-kind"
        label="Kind"
        required
        placeholder="Choose a kind"
        options={COURSE_KINDS}
        error={errors.kind && errors.kind.message}
        {...register('kind', { required: 'Choose a kind.' })}
      />

      <ColourPicker
        value={colour}
        code={code}
        onChange={(next) => setValue('colour', next, { shouldDirty: true })}
      />
    </FormDialog>
  )
}
