// Both / A / B, the filter that chooses which week the grid shows.
//
// It is hidden when no card of the routine runs in one week only, because all
// three buttons would then draw exactly the same page.

import { useEffect } from 'react'

import { hasAlternateWeeks } from './layout.js'
import SegmentedControl from '../ui/SegmentedControl.jsx'

const ORDER = ['both', 'A', 'B']

export default function WeekToggle({ view, week, onChange }) {
  // Part 7.8: W steps to the next week filter.
  useEffect(() => {
    function handle(event) {
      const inAField = ['INPUT', 'TEXTAREA', 'SELECT'].includes(event.target.tagName)
      if (inAField || event.ctrlKey || event.metaKey || event.altKey) {
        return
      }
      if (event.key === 'w' || event.key === 'W') {
        onChange(ORDER[(ORDER.indexOf(week) + 1) % ORDER.length])
      }
    }

    window.addEventListener('keydown', handle)
    return () => window.removeEventListener('keydown', handle)
  })

  if (!hasAlternateWeeks(view?.cards)) {
    return null
  }

  return (
    <SegmentedControl
      label="Week"
      value={week}
      onChange={onChange}
      options={[
        { value: 'both', label: 'Both' },
        { value: 'A', label: view.labels?.week_a || 'Week A' },
        { value: 'B', label: view.labels?.week_b || 'Week B' },
      ]}
    />
  )
}
