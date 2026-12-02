// The line under a list: which rows are shown, the page buttons, and how many
// rows a page holds.

import { ChevronLeft, ChevronRight } from 'lucide-react'

import IconButton from './IconButton.jsx'
import { PAGE_SIZES } from '../../lib/useListQuery.js'
import { cn } from '../../lib/cn.js'

export default function Pagination({ total, page, pageSize, onPage, onPageSize }) {
  const pages = Math.max(1, Math.ceil(total / pageSize))
  const first = total === 0 ? 0 : (page - 1) * pageSize + 1
  const last = Math.min(page * pageSize, total)

  return (
    <div className="flex flex-wrap items-center gap-3 border-t border-border px-4 py-2">
      <p className="tabular text-detail text-muted">
        Showing {first}–{last} of {total}
      </p>

      <div className="ml-auto flex items-center gap-1">
        <IconButton
          icon={ChevronLeft}
          label="Previous page"
          disabled={page <= 1}
          onClick={() => onPage(page - 1)}
        />
        {/* Only a few numbers are shown, so a long list does not fill the line. */}
        {Array.from({ length: pages })
          .map((_, index) => index + 1)
          .filter((number) => Math.abs(number - page) <= 2 || number === 1 || number === pages)
          .map((number) => (
            <button
              key={number}
              type="button"
              onClick={() => onPage(number)}
              aria-current={number === page ? 'page' : undefined}
              className={cn(
                'tabular h-control min-w-control rounded-control px-2 text-body',
                number === page ? 'bg-brand-50 font-medium text-brand-700' : 'hover:bg-page',
              )}
            >
              {number}
            </button>
          ))}
        <IconButton
          icon={ChevronRight}
          label="Next page"
          disabled={page >= pages}
          onClick={() => onPage(page + 1)}
        />

        <select
          aria-label="Rows on a page"
          value={pageSize}
          onChange={(event) => onPageSize(Number(event.target.value))}
          className="ml-2 h-control rounded-control border border-border bg-surface px-2 text-body"
        >
          {PAGE_SIZES.map((size) => (
            <option key={size} value={size}>
              {size}
            </option>
          ))}
        </select>
      </div>
    </div>
  )
}
