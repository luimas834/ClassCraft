// The controls that choose what one page of the grid shows.
//
// Three buttons for Classes, Teachers and Rooms, a searchable list of the
// items of that kind, and arrows to step through them. The keys 1, 2, 3 pick
// a view and [ and ] step, as Part 7.8 asks.

import { ChevronLeft, ChevronRight } from 'lucide-react'
import { useEffect } from 'react'

import { itemsOf } from './layout.js'
import IconButton from '../ui/IconButton.jsx'
import SegmentedControl from '../ui/SegmentedControl.jsx'
import Select from '../ui/Select.jsx'

const VIEW_OPTIONS = [
  { value: 'class', label: 'Classes' },
  { value: 'teacher', label: 'Teachers' },
  { value: 'room', label: 'Rooms' },
]

// Which view the number keys choose.
const KEY_TO_VIEW = { 1: 'class', 2: 'teacher', 3: 'room' }

export default function ViewPicker({ view, viewKind, itemId, onChange, disabled = false }) {
  const items = itemsOf(view, viewKind)
  const position = items.findIndex((one) => String(one.id) === String(itemId))

  const atStart = position <= 0
  const atEnd = position < 0 || position >= items.length - 1

  function step(by) {
    const next = items[position + by]
    if (next) {
      onChange({ view: viewKind, itemId: next.id })
    }
  }

  // Part 7.8: single letters and digits do nothing while somebody is typing.
  useEffect(() => {
    function handle(event) {
      const inAField = ['INPUT', 'TEXTAREA', 'SELECT'].includes(event.target.tagName)
      if (inAField || event.ctrlKey || event.metaKey || event.altKey) {
        return
      }
      if (KEY_TO_VIEW[event.key]) {
        onChange({ view: KEY_TO_VIEW[event.key], itemId: null })
      }
      if (event.key === '[') {
        step(-1)
      }
      if (event.key === ']') {
        step(1)
      }
    }

    window.addEventListener('keydown', handle)
    return () => window.removeEventListener('keydown', handle)
  })

  return (
    <div className="flex flex-wrap items-center gap-2">
      <SegmentedControl
        label="What this page shows"
        value={viewKind}
        onChange={(next) => onChange({ view: next, itemId: null })}
        options={VIEW_OPTIONS}
      />

      <IconButton
        icon={ChevronLeft}
        label="Previous"
        disabled={disabled || atStart}
        onClick={() => step(-1)}
      />

      <div className="min-w-56">
        {/* No visible label: the three buttons next to it already say what
            the list is for, so the name is given to screen readers only. */}
        <Select
          id="grid-item"
          aria-label="Choose what to show"
          placeholder={placeholderFor(viewKind)}
          options={items.map((one) => ({ value: one.id, label: one.label }))}
          value={itemId ?? ''}
          disabled={disabled}
          onChange={(event) => onChange({ view: viewKind, itemId: event.target.value || null })}
        />
      </div>

      <IconButton
        icon={ChevronRight}
        label="Next"
        disabled={disabled || atEnd}
        onClick={() => step(1)}
      />
    </div>
  )
}

/** "Choose a class…", which is also the empty state's instruction. */
export function placeholderFor(viewKind) {
  if (viewKind === 'teacher') {
    return 'Choose a teacher…'
  }
  if (viewKind === 'room') {
    return 'Choose a room…'
  }
  return 'Choose a class…'
}
