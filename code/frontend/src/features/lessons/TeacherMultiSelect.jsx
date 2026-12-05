// The teachers of a lesson, as removable chips (SCR-15).
//
// A lesson may have none: the project and thesis slots of the department are
// supervised by many people and are entered without a teacher, which is why
// the hint says so instead of the field being required.

import { X } from 'lucide-react'

import Field from '../../components/ui/Field.jsx'
import IconButton from '../../components/ui/IconButton.jsx'

export const TEACHER_HINT = 'Leave empty for project slots.'

export default function TeacherMultiSelect({ chosen, teachers, onChange }) {
  const left = teachers.filter((teacher) => !chosen.includes(teacher.id))
  const picked = chosen
    .map((id) => teachers.find((teacher) => teacher.id === id))
    .filter(Boolean)

  return (
    <Field id="lesson-teachers" label="Teachers" hint={TEACHER_HINT}>
      {() => (
        <div className="flex flex-wrap items-center gap-2">
          {picked.map((teacher) => (
            <span
              key={teacher.id}
              className="flex items-center gap-1 rounded-control border border-border bg-page px-2 py-1 text-body text-text"
            >
              {teacher.code}
              <IconButton
                icon={X}
                label={`Remove ${teacher.code}`}
                onClick={() => onChange(chosen.filter((id) => id !== teacher.id))}
              />
            </span>
          ))}

          <select
            aria-label="Add teacher"
            value=""
            onChange={(event) => {
              const id = Number(event.target.value)
              if (id) {
                onChange([...chosen, id])
              }
            }}
            className="h-control rounded-control border border-border bg-surface px-2 text-body text-text"
          >
            <option value="">add teacher…</option>
            {left.map((teacher) => (
              <option key={teacher.id} value={String(teacher.id)}>
                {teacher.code} — {teacher.name}
              </option>
            ))}
          </select>
        </div>
      )}
    </Field>
  )
}
