// The add-and-edit lesson form of SCR-15.
//
// The most important form in the app: a lesson says which teacher teaches
// which course to which class, how long, how often and where. Every piece has
// its own small component, and this file holds them together and decides when
// Save may be pressed.

import { useEffect, useState } from 'react'
import { Plus } from 'lucide-react'

import AudiencePicker, { audiencesAreValid, emptyAudience } from './AudiencePicker.jsx'
import FixedSlots, { slotsAreValid } from './FixedSlots.jsx'
import RoomChoice, { checkRoom } from './RoomChoice.jsx'
import TeacherMultiSelect from './TeacherMultiSelect.jsx'
import Button from '../../components/ui/Button.jsx'
import Checkbox from '../../components/ui/Checkbox.jsx'
import Field from '../../components/ui/Field.jsx'
import FormDialog from '../../components/ui/FormDialog.jsx'
import Input from '../../components/ui/Input.jsx'
import SegmentedControl from '../../components/ui/SegmentedControl.jsx'
import { WEEK_PATTERNS } from '../../lib/kinds.js'

export const COURSE_MISSING = 'Choose a course.'
export const PER_WEEK_RULE = 'Enter a number from 1 to 10.'
export const NOTE_RULE = 'Use at most 300 characters.'
export const SAME_DAY_LABEL = 'This lesson may be held more than once on the same day'

const LENGTHS = [
  { value: '1', label: '1 period' },
  { value: '2', label: '2 periods' },
  { value: '3', label: '3 periods' },
]

/** "The period grid has no block of 2 periods." */
export function noBlockMessage(length) {
  return `The period grid has no block of ${length} periods.`
}

function emptyLesson() {
  return {
    course_id: '',
    teacher_ids: [],
    audiences: [emptyAudience()],
    length_periods: 1,
    per_week: 1,
    week_pattern: 'all',
    room_mode: 'group',
    room_group_id: '',
    fixed_room_id: '',
    allow_same_day: false,
    note: '',
    slots: [{ fixed_day_id: null, fixed_period_id: null, fixed_reason: 'committee' }],
  }
}

/** A lesson from the API in the shape this form works with. */
function formValues(lesson) {
  return {
    course_id: String(lesson.course.id),
    teacher_ids: lesson.teacher_ids,
    audiences: lesson.audiences.map((audience) => ({
      class_id: String(audience.class_id),
      group_id: audience.group_id ? String(audience.group_id) : '',
    })),
    length_periods: lesson.length_periods,
    per_week: lesson.per_week,
    week_pattern: lesson.week_pattern,
    room_mode: lesson.room_mode,
    room_group_id: lesson.room_group_id ? String(lesson.room_group_id) : '',
    fixed_room_id: lesson.fixed_room_id ? String(lesson.fixed_room_id) : '',
    allow_same_day: lesson.allow_same_day,
    note: lesson.note ?? '',
    slots: lesson.cards.map((card) => ({
      fixed_day_id: card.fixed_day_id ? String(card.fixed_day_id) : null,
      fixed_period_id: card.fixed_period_id ? String(card.fixed_period_id) : null,
      fixed_reason: card.fixed_reason ?? 'committee',
    })),
  }
}

export default function LessonForm({
  open,
  onClose,
  lesson,
  duplicating = false,
  courses,
  classes,
  teachers,
  groups,
  rooms,
  days,
  periods,
  onSave,
  onConfirm,
  onAddCourse,
  saving,
}) {
  const editing = Boolean(lesson && lesson.id && !duplicating)
  const [values, setValues] = useState(emptyLesson())
  const [touched, setTouched] = useState(false)
  const [problem, setProblem] = useState(null)

  useEffect(() => {
    if (!open) {
      return
    }
    setValues(lesson ? formValues(lesson) : emptyLesson())
    setTouched(false)
    setProblem(null)
  }, [lesson, open])

  function change(updates) {
    setValues((was) => ({ ...was, ...updates }))
    setTouched(true)
    setProblem(null)
  }

  // One row per weekly meeting: the list grows and shrinks with Times per week.
  // The box may be emptied while typing, which is not a number yet and so is
  // not a usable lesson either; the rule under the box says so.
  function changePerWeek(typed) {
    const count = Number(typed)
    const rows = typed === '' || Number.isNaN(count) ? 0 : Math.min(Math.max(count, 0), 10)
    const slots = Array.from(
      { length: rows },
      (_, index) =>
        values.slots[index] ?? {
          fixed_day_id: null,
          fixed_period_id: null,
          fixed_reason: 'committee',
        },
    )
    change({ per_week: typed === '' ? '' : count, slots })
  }

  const blockExists =
    values.length_periods <= 1 || periods.some((period) => period.starts_block)

  const usable =
    Boolean(values.course_id) &&
    audiencesAreValid(values.audiences) &&
    values.per_week >= 1 &&
    values.per_week <= 10 &&
    !checkRoom(values) &&
    slotsAreValid(values.slots) &&
    blockExists &&
    values.note.length <= 300

  async function submit(event) {
    event.preventDefault()
    try {
      await onSave({
        course_id: Number(values.course_id),
        teacher_ids: values.teacher_ids,
        audiences: values.audiences.map((audience) => ({
          class_id: Number(audience.class_id),
          group_id: audience.group_id ? Number(audience.group_id) : null,
        })),
        length_periods: Number(values.length_periods),
        per_week: Number(values.per_week),
        week_pattern: values.week_pattern,
        room_mode: values.room_mode,
        room_group_id: values.room_group_id ? Number(values.room_group_id) : null,
        fixed_room_id: values.fixed_room_id ? Number(values.fixed_room_id) : null,
        allow_same_day: values.allow_same_day,
        note: values.note.trim() || null,
        slots: values.slots,
      })
    } catch (error) {
      const fields = error.fields ?? {}
      setProblem(fields.length_periods ?? fields.per_week ?? fields.note ?? error.message)
    }
  }

  return (
    <FormDialog
      open={open}
      onClose={onClose}
      title={editing ? 'Edit lesson' : 'Add lesson'}
      onSubmit={submit}
      canSave={usable && !saving}
      saving={saving}
      dirty={touched}
      width="large"
    >
      {editing && lesson.needs_confirmation && (
        <div className="flex flex-wrap items-center justify-between gap-2 rounded-control border border-warning bg-warning-bg p-2">
          <p className="text-body text-text">Needs confirmation: {lesson.needs_confirmation}</p>
          <Button variant="secondary" onClick={() => onConfirm(lesson.id)}>
            Mark as confirmed
          </Button>
        </div>
      )}

      <Field id="lesson-course" label="Course" required error={!values.course_id && touched ? COURSE_MISSING : null}>
        {() => (
          <div className="flex flex-wrap items-center gap-2">
            <select
              id="lesson-course"
              value={values.course_id}
              onChange={(event) => change({ course_id: event.target.value })}
              className="h-control min-w-0 flex-1 rounded-control border border-border bg-surface px-2 text-body text-text"
            >
              <option value="">Choose a course</option>
              {courses.map((course) => (
                <option key={course.id} value={String(course.id)}>
                  {course.code}
                  {course.title ? ` — ${course.title}` : ''}
                </option>
              ))}
            </select>
            <Button variant="ghost" icon={Plus} onClick={onAddCourse}>
              Add course
            </Button>
          </div>
        )}
      </Field>

      <AudiencePicker
        audiences={values.audiences}
        classes={classes}
        onChange={(audiences) => change({ audiences })}
      />

      <TeacherMultiSelect
        chosen={values.teacher_ids}
        teachers={teachers}
        onChange={(teacher_ids) => change({ teacher_ids })}
      />

      <div className="flex flex-wrap items-end gap-4">
        <Field
          id="lesson-length"
          label="Length"
          required
          error={blockExists ? null : noBlockMessage(values.length_periods)}
        >
          {() => (
            <SegmentedControl
              label="Length"
              value={String(values.length_periods)}
              onChange={(value) => change({ length_periods: Number(value) })}
              options={LENGTHS}
            />
          )}
        </Field>

        <Input
          id="lesson-per-week"
          label="Times per week"
          required
          type="number"
          min={1}
          max={10}
          value={values.per_week}
          onChange={(event) => changePerWeek(event.target.value)}
          error={values.per_week < 1 || values.per_week > 10 ? PER_WEEK_RULE : null}
        />
      </div>

      <Field id="lesson-weeks" label="Weeks" required>
        {() => (
          <SegmentedControl
            label="Weeks"
            value={values.week_pattern}
            onChange={(week_pattern) => change({ week_pattern })}
            options={WEEK_PATTERNS}
          />
        )}
      </Field>

      <RoomChoice
        value={values}
        groups={groups}
        rooms={rooms}
        onChange={(next) => change(next)}
      />

      <FixedSlots
        slots={values.slots}
        days={days.filter((day) => day.is_active)}
        periods={periods}
        length={values.length_periods}
        onChange={(slots) => change({ slots })}
      />

      <Checkbox
        id="lesson-same-day"
        label={SAME_DAY_LABEL}
        checked={values.allow_same_day}
        onChange={(event) => change({ allow_same_day: event.target.checked })}
      />

      <Input
        id="lesson-note"
        label="Note"
        value={values.note}
        onChange={(event) => change({ note: event.target.value })}
        error={values.note.length > 300 ? NOTE_RULE : null}
      />

      {problem && <p className="text-detail text-danger">{problem}</p>}
    </FormDialog>
  )
}
