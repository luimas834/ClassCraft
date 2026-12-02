// The search box above a list.
//
// It shows what is being typed at once and leaves the waiting to
// useListQuery, so the list is not asked for on every letter.

import { Search } from 'lucide-react'

export default function SearchBox({ value, onChange, label = 'Search', placeholder = 'Search…' }) {
  return (
    <div className="relative">
      <Search
        size={16}
        aria-hidden="true"
        className="pointer-events-none absolute left-3 top-2.5 text-muted"
      />
      <input
        type="search"
        aria-label={label}
        value={value}
        onChange={(event) => onChange(event.target.value)}
        placeholder={placeholder}
        className="h-control w-56 rounded-control border border-border bg-surface pl-9 pr-3
                   text-body text-text placeholder:text-muted"
      />
    </div>
  )
}
