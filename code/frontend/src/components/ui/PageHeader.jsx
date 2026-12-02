// The first line of every screen: the title with a count beside it, and the
// one green button that is the obvious next step (Part 7 rule 1).

export default function PageHeader({ title, count, children }) {
  return (
    <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
      <h1 className="text-title font-semibold text-text">
        {title}
        {count !== undefined && count !== null && <span className="tabular"> ({count})</span>}
      </h1>
      {children && <div className="flex items-center gap-2">{children}</div>}
    </div>
  )
}
