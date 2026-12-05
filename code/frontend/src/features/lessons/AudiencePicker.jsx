// Who attends a lesson (SCR-15).
//
// One row per class. A lesson for several classes is a joint lesson: one
// meeting, several class pages. The group select offers "Entire class" and the
// groups of the chosen class, labelled by the division they belong to, because
// two groups of one division may be taught at the same time and two groups of
// different divisions may not.

import { Plus, X } from 'lucide-react'

import Button from '../../components/ui/Button.jsx'
import Field from '../../components/ui/Field.jsx'
import IconButton from '../../components/ui/IconButton.jsx'

export const ENTIRE_CLASS = 'Entire class'
export const CLASS_MISSING = 'Choose at least one class.'
export const CLASS_TWICE = 'This class is listed twice.'

/** A row with no class chosen yet. */
export function emptyAudience() {
  return { class_id: '', group_id: '' }
}

/** Which rows name a class that another row already names. */
export function checkAudiences(audiences) {
  const counted = new Map()
  audiences.forEach((audience) => {
    if (audience.class_id) {
      counted.set(audience.class_id, (counted.get(audience.class_id) ?? 0) + 1)
    }
  })

  return audiences.map((audience) => {
    if (!audience.class_id) {
      return CLASS_MISSING
    }
    // Two rows for one class would make the class clash with itself, whatever
    // groups they name.
    return counted.get(audience.class_id) > 1 ? CLASS_TWICE : null
  })
}

export function audiencesAreValid(audiences) {
  return audiences.length > 0 && checkAudiences(audiences).every((problem) => !problem)
}

/** "Division 1 · 1A", so two groups with the same name stay apart. */
function groupOptions(klass) {
  if (!klass) {
    return []
  }
  return klass.divisions.flatMap((division, index) =>
    division.groups.map((group) => ({
      value: String(group.id),
      label: `Division ${index + 1} · ${group.name}`,
    })),
  )
}

export default function AudiencePicker({ audiences, classes, onChange, error }) {
  const problems = checkAudiences(audiences)

  function change(index, updates) {
    onChange(audiences.map((old, at) => (at === index ? { ...old, ...updates } : old)))
  }

  return (
    <Field id="lesson-for" label="For" required error={error}>
      {() => (
        <div className="flex flex-col gap-2">
          {audiences.map((audience, index) => {
            const klass = classes.find((item) => String(item.id) === String(audience.class_id))
            const groups = groupOptions(klass)

            return (
              <div key={index} className="flex flex-col gap-0.5">
                <div className="flex flex-wrap items-center gap-2">
                  <select
                    aria-label={`Class ${index + 1}`}
                    value={audience.class_id}
                    onChange={(event) =>
                      // A new class means the old group no longer exists.
                      change(index, { class_id: event.target.value, group_id: '' })
                    }
                    className="h-control rounded-control border border-border bg-surface px-2 text-body text-text"
                  >
                    <option value="">Choose a class</option>
                    {classes.map((item) => (
                      <option key={item.id} value={String(item.id)}>
                        {item.code}
                      </option>
                    ))}
                  </select>

                  <select
                    aria-label={`Group ${index + 1}`}
                    value={audience.group_id}
                    disabled={groups.length === 0}
                    onChange={(event) => change(index, { group_id: event.target.value })}
                    className="h-control rounded-control border border-border bg-surface px-2 text-body text-text disabled:text-muted"
                  >
                    <option value="">{ENTIRE_CLASS}</option>
                    {groups.map((option) => (
                      <option key={option.value} value={option.value}>
                        {option.label}
                      </option>
                    ))}
                  </select>

                  {audiences.length > 1 && (
                    <IconButton
                      icon={X}
                      label={`Remove class ${index + 1}`}
                      onClick={() => onChange(audiences.filter((_, at) => at !== index))}
                    />
                  )}
                </div>

                {problems[index] === CLASS_TWICE && (
                  <p className="text-detail text-danger">{CLASS_TWICE}</p>
                )}
              </div>
            )
          })}

          <div className="flex items-center gap-2">
            <Button
              variant="ghost"
              icon={Plus}
              onClick={() => onChange([...audiences, emptyAudience()])}
            >
              Add another class
            </Button>
            {audiences.length > 1 && <span className="text-detail text-muted">joint lesson</span>}
          </div>
        </div>
      )}
    </Field>
  )
}
