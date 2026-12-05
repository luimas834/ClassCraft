// The divisions and groups editor that sits inside the class form (SCR-13).
//
// A division splits a class into groups that may be taught at the same time.
// The editor keeps the id of every division and group it was given, because
// the server matches them by id: a chip that keeps its id keeps its lessons,
// and a chip without one is a new group.

import { Plus, X } from 'lucide-react'

import Button from '../../components/ui/Button.jsx'
import IconButton from '../../components/ui/IconButton.jsx'

export const DIVISION_HELP =
  'A division splits the class into groups. Groups of the same division can have lessons at the same time.'

export const GROUP_NAME_MISSING = 'Enter a group name.'
export const GROUP_NAME_TWICE = 'Group names must be different inside one class.'
export const DIVISION_NEEDS_GROUP = 'A division needs at least one group.'
export const SIZE_RULE = 'Enter a whole number from 1 to 500.'

/** A group chip with no id yet: the server reads that as "add this one". */
function newGroup() {
  return { id: null, name: '', size: '' }
}

/** Which rule each division and group breaks, if any. */
export function checkDivisions(divisions) {
  // A name used twice anywhere in the class, whatever division it is in.
  const seen = new Map()
  divisions.forEach((division) => {
    division.groups.forEach((group) => {
      const name = group.name.trim().toLowerCase()
      if (name) {
        seen.set(name, (seen.get(name) ?? 0) + 1)
      }
    })
  })

  return divisions.map((division) => ({
    division: division.groups.length === 0 ? DIVISION_NEEDS_GROUP : null,
    groups: division.groups.map((group) => {
      const name = group.name.trim()
      if (!name) {
        return GROUP_NAME_MISSING
      }
      if (seen.get(name.toLowerCase()) > 1) {
        return GROUP_NAME_TWICE
      }
      if (group.size !== '' && (Number(group.size) < 1 || Number(group.size) > 500)) {
        return SIZE_RULE
      }
      return null
    }),
  }))
}

/** True when every division and group of the class is usable. */
export function divisionsAreValid(divisions) {
  return checkDivisions(divisions).every(
    (problem) => !problem.division && problem.groups.every((message) => !message),
  )
}

function GroupChip({ group, problem, inUse, onChange, onRemove }) {
  return (
    <div className="flex flex-col gap-0.5">
      <div className="flex items-center gap-1 rounded-control border border-border bg-page px-2 py-1">
        <input
          aria-label="Group name"
          value={group.name}
          onChange={(event) => onChange({ ...group, name: event.target.value })}
          className="w-24 bg-transparent text-body text-text outline-none placeholder:text-muted"
          placeholder="Name"
        />
        <input
          aria-label="Group students"
          type="number"
          min={1}
          max={500}
          value={group.size}
          onChange={(event) => onChange({ ...group, size: event.target.value })}
          className="tabular w-16 bg-transparent text-body text-text outline-none placeholder:text-muted"
          placeholder="( )"
        />
        <IconButton icon={X} label={`Remove group ${group.name || 'without a name'}`} onClick={onRemove} />
      </div>
      {(problem || inUse) && <p className="text-detail text-danger">{inUse ?? problem}</p>}
    </div>
  )
}

export default function DivisionsEditor({ divisions, onChange, inUse = {} }) {
  const problems = checkDivisions(divisions)

  function changeDivision(index, division) {
    onChange(divisions.map((old, at) => (at === index ? division : old)))
  }

  return (
    <div className="flex flex-col gap-2">
      <div>
        <p className="text-body font-medium text-text">Divisions</p>
        <p className="text-detail text-muted">{DIVISION_HELP}</p>
      </div>

      {divisions.map((division, index) => (
        <div
          key={division.id ?? `new-${index}`}
          className="flex flex-col gap-1 rounded-control border border-border p-2"
        >
          <div className="flex flex-wrap items-start gap-2">
            <span className="mt-2 text-body font-medium text-text">Division {index + 1}</span>

            {division.groups.map((group, at) => (
              <GroupChip
                key={group.id ?? `new-${at}`}
                group={group}
                problem={problems[index].groups[at]}
                inUse={group.id ? inUse[group.id] : undefined}
                onChange={(next) =>
                  changeDivision(index, {
                    ...division,
                    groups: division.groups.map((old, where) => (where === at ? next : old)),
                  })
                }
                onRemove={() =>
                  changeDivision(index, {
                    ...division,
                    groups: division.groups.filter((_, where) => where !== at),
                  })
                }
              />
            ))}

            <Button
              variant="ghost"
              icon={Plus}
              onClick={() =>
                changeDivision(index, { ...division, groups: [...division.groups, newGroup()] })
              }
            >
              group
            </Button>

            <Button
              variant="ghost"
              onClick={() => onChange(divisions.filter((_, where) => where !== index))}
            >
              Remove division
            </Button>
          </div>

          {problems[index].division && (
            <p className="text-detail text-danger">{problems[index].division}</p>
          )}
        </div>
      ))}

      <div>
        <Button
          variant="secondary"
          icon={Plus}
          onClick={() => onChange([...divisions, { id: null, name: null, groups: [newGroup()] }])}
        >
          Add division
        </Button>
      </div>
    </div>
  )
}
