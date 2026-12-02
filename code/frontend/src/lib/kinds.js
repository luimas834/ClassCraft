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

/** "lab" becomes "Lab". Used in the table and in the room-group message. */
export function kindLabel(kinds, value) {
  const found = kinds.find((kind) => kind.value === value)
  return found ? found.label : value
}
