// The three room types and the three course kinds, with the words the screens
// show. The API stores the lower-case value; a screen never writes either list
// by hand.

export const ROOM_KINDS = [
  { value: 'classroom', label: 'Classroom' },
  { value: 'lab', label: 'Lab' },
  { value: 'other', label: 'Other' },
]

export const COURSE_KINDS = [
  { value: 'theory', label: 'Theory' },
  { value: 'lab', label: 'Lab' },
  { value: 'other', label: 'Other' },
]

// The three kinds of class (SCR-13). "Project" holds the project and thesis
// slots, which are the only lessons allowed twice on one day.
export const CLASS_KINDS = [
  { value: 'regular', label: 'Regular' },
  { value: 'service', label: 'Other department' },
  { value: 'project', label: 'Project' },
]

// How often a lesson repeats (SCR-15).
export const WEEK_PATTERNS = [
  { value: 'all', label: 'Every week' },
  { value: 'A', label: 'Week A only' },
  { value: 'B', label: 'Week B only' },
]

/** "lab" becomes "Lab". Used in the table and in the room-group message. */
export function kindLabel(kinds, value) {
  const found = kinds.find((kind) => kind.value === value)
  return found ? found.label : value
}
