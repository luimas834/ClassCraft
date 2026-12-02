// One filter above a list: a small drop-down whose first choice is "All".
// The chosen value lives in the address, so the list can be shared as a link.

export default function FilterSelect({ label, value, onChange, options, allLabel = 'All' }) {
  return (
    <select
      aria-label={label}
      value={value ?? ''}
      onChange={(event) => onChange(event.target.value)}
      className="h-control rounded-control border border-border bg-surface px-3 text-body text-text"
    >
      <option value="">
        {label}: {allLabel}
      </option>
      {options.map((option) => (
        <option key={option.value} value={option.value}>
          {label}: {option.label}
        </option>
      ))}
    </select>
  )
}
