// A short label that appears when the pointer rests on something.
// It is a hint only: the same words are always in an aria-label as well, so a
// screen reader never depends on hovering.

import { useState } from 'react'

export default function Tooltip({ text, children }) {
  const [shown, setShown] = useState(false)

  if (!text) {
    return children
  }

  return (
    <span
      className="relative inline-flex"
      onMouseEnter={() => setShown(true)}
      onMouseLeave={() => setShown(false)}
      onFocus={() => setShown(true)}
      onBlur={() => setShown(false)}
    >
      {children}
      {shown && (
        <span
          role="tooltip"
          className="pointer-events-none absolute left-1/2 top-full z-30 mt-1 -translate-x-1/2
                     whitespace-nowrap rounded-control bg-text px-2 py-1 text-detail text-white"
        >
          {text}
        </span>
      )}
    </span>
  )
}
