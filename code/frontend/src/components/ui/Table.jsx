// The table of a list screen.
//
// A screen gives it a column list and the rows; it does the sorting arrows,
// the row height and the actions column. It does not fetch anything and knows
// nothing about pages.

import { ChevronDown, ChevronUp } from 'lucide-react'

import { cn } from '../../lib/cn.js'

// A column is { key, title, sortable, render(row), align }.
export default function Table({ columns, rows, rowKey = (row) => row.id, sort, onSort, caption }) {
  return (
    <table className="w-full border-collapse text-body">
      {caption && <caption className="sr-only">{caption}</caption>}
      <thead>
        <tr className="border-b border-border text-left">
          {columns.map((column) => {
            // The sort value is "code" going up and "-code" coming down.
            const descending = sort === `-${column.key}`
            const ascending = sort === column.key
            return (
              <th
                key={column.key}
                scope="col"
                aria-sort={ascending ? 'ascending' : descending ? 'descending' : undefined}
                className={cn('px-4 py-2 text-detail font-semibold text-muted', column.className)}
              >
                {column.sortable && onSort ? (
                  <button
                    type="button"
                    onClick={() => onSort(column.key)}
                    className="inline-flex items-center gap-1 hover:text-text"
                  >
                    {column.title}
                    {ascending && <ChevronUp size={14} aria-hidden="true" />}
                    {descending && <ChevronDown size={14} aria-hidden="true" />}
                  </button>
                ) : (
                  column.title
                )}
              </th>
            )
          })}
        </tr>
      </thead>
      <tbody>
        {rows.map((row) => (
          <tr key={rowKey(row)} className="h-row border-b border-border hover:bg-page">
            {columns.map((column) => (
              <td key={column.key} className={cn('px-4 align-middle', column.className)}>
                {column.render ? column.render(row) : row[column.key]}
              </td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  )
}
