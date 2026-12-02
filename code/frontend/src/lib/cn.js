// Joins class names and drops the ones that are false or undefined.
// Components use it so a condition can add a class without string juggling.

import clsx from 'clsx'

export function cn(...parts) {
  return clsx(parts)
}
