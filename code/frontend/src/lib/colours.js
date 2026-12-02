// The twelve course card colours of Part 7.1 and the rule for picking one.
//
// This file is the only place the palette is written down. Tailwind reads it
// too, so a class name like bg-course-4-bg and a value used in a style come
// from the same list and can never drift apart.

export const courseColours = [
  { background: '#DBEAFE', border: '#3B82F6' },
  { background: '#DCFCE7', border: '#22C55E' },
  { background: '#FEF3C7', border: '#F59E0B' },
  { background: '#FFE4E6', border: '#F43F5E' },
  { background: '#EDE9FE', border: '#8B5CF6' },
  { background: '#CFFAFE', border: '#06B6D4' },
  { background: '#FFEDD5', border: '#F97316' },
  { background: '#ECFCCB', border: '#84CC16' },
  { background: '#FCE7F3', border: '#EC4899' },
  { background: '#CCFBF1', border: '#14B8A6' },
  { background: '#E0E7FF', border: '#6366F1' },
  { background: '#E7E5E4', border: '#78716C' },
]

/** Add up the character codes of a text and wrap it into the palette.
 *
 * The same text always gives the same number, so a course keeps its colour on
 * every screen and after every reload without storing anything.
 */
export function colourIndexFor(text) {
  const letters = String(text ?? '')
  let total = 0
  for (let position = 0; position < letters.length; position += 1) {
    total += letters.charCodeAt(position)
  }
  return total % courseColours.length
}

/** The colour index of a course: the chosen one, or the automatic one.
 *
 * `colour` is null until the committee picks a swatch, which is the normal
 * case; then the course code decides.
 */
export function courseColour(course) {
  if (course && course.colour !== null && course.colour !== undefined) {
    return Number(course.colour) % courseColours.length
  }
  return colourIndexFor(course ? course.code : '')
}

/** The colour index for "Colour by teacher", from the teacher's code. */
export function teacherColour(code) {
  return colourIndexFor(code)
}

/** The two values a card needs to paint itself. */
export function colourValues(index) {
  return courseColours[index % courseColours.length]
}
