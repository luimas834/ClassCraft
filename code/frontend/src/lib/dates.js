// Turns the times the API sends into the short words a screen shows.
// The API stores everything in UTC (Part 6); the browser prints it in the
// reader's own time zone.

/** "2026-01-03T09:12:00Z" becomes "3 Jan". */
export function shortDate(value) {
  if (!value) {
    return null
  }
  const when = new Date(value)
  if (Number.isNaN(when.getTime())) {
    return null
  }
  return when.toLocaleDateString('en-GB', { day: 'numeric', month: 'short' })
}
