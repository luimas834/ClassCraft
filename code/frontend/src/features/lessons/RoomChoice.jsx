// What room a lesson needs (SCR-15).
//
// Three ways of saying it, and the solver reads each one differently: any room
// of a group is a free choice it may make, one exact room is a decision it may
// not change, and no room is a lesson that needs none at all.

import Field from '../../components/ui/Field.jsx'

export const GROUP_MISSING = 'Choose a room group.'
export const ROOM_MISSING = 'Choose a room.'

export const ROOM_MODES = [
  { value: 'group', label: 'Any room of a group' },
  { value: 'fixed', label: 'One exact room' },
  { value: 'none', label: 'No room' },
]

/** The message the chosen mode is missing, if any. */
export function checkRoom({ room_mode, room_group_id, fixed_room_id }) {
  if (room_mode === 'group' && !room_group_id) {
    return GROUP_MISSING
  }
  if (room_mode === 'fixed' && !fixed_room_id) {
    return ROOM_MISSING
  }
  return null
}

export default function RoomChoice({ value, groups, rooms, onChange }) {
  const problem = checkRoom(value)

  return (
    <Field id="lesson-room" label="Room" required error={problem}>
      {() => (
        <div className="flex flex-col gap-1">
          {ROOM_MODES.map((mode) => (
            <div key={mode.value} className="flex flex-wrap items-center gap-2">
              <label className="flex items-center gap-2 text-body text-text">
                <input
                  type="radio"
                  name="room-mode"
                  value={mode.value}
                  checked={value.room_mode === mode.value}
                  onChange={() =>
                    // Switching mode drops what the other mode had chosen, so
                    // a lesson can never carry both a group and an exact room.
                    onChange({ room_mode: mode.value, room_group_id: '', fixed_room_id: '' })
                  }
                  className="h-4 w-4 border-border text-brand-600"
                />
                {mode.label}
              </label>

              {mode.value === 'group' && value.room_mode === 'group' && (
                <select
                  aria-label="Room group"
                  value={value.room_group_id}
                  onChange={(event) => onChange({ ...value, room_group_id: event.target.value })}
                  className="h-control rounded-control border border-border bg-surface px-2 text-body text-text"
                >
                  <option value="">Choose a room group</option>
                  {groups.map((group) => (
                    <option key={group.id} value={String(group.id)}>
                      {group.name}
                    </option>
                  ))}
                </select>
              )}

              {mode.value === 'fixed' && value.room_mode === 'fixed' && (
                <select
                  aria-label="Exact room"
                  value={value.fixed_room_id}
                  onChange={(event) => onChange({ ...value, fixed_room_id: event.target.value })}
                  className="h-control rounded-control border border-border bg-surface px-2 text-body text-text"
                >
                  <option value="">Choose a room</option>
                  {rooms.map((room) => (
                    <option key={room.id} value={String(room.id)}>
                      {room.name}
                    </option>
                  ))}
                </select>
              )}
            </div>
          ))}
        </div>
      )}
    </Field>
  )
}
