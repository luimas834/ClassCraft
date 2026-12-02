// The frame of every data screen (Part 7.2).
//
// Title with a count and one green button, then search and filters, then one
// of four things: grey rows while loading, a sentence when the request failed,
// an empty state, or the table with its page line. A new data screen needs a
// column list, a filter list and a form; this file does the rest.

import ErrorState from './ErrorState.jsx'
import Pagination from './Pagination.jsx'
import PageHeader from './PageHeader.jsx'
import SearchBox from './SearchBox.jsx'
import { SkeletonRows } from './Skeleton.jsx'
import Button from './Button.jsx'
import EmptyState from './EmptyState.jsx'

export default function ListPage({
  title,
  count,
  primaryAction,
  searchLabel,
  searchValue,
  onSearch,
  filters,
  isFiltered,
  onClearFilters,
  isLoading,
  isError,
  errorMessage,
  onRetry,
  isEmpty,
  emptyState,
  columnCount = 5,
  children,
  pagination,
  aside,
}) {
  return (
    <div>
      <PageHeader title={title} count={count}>
        {primaryAction}
      </PageHeader>

      <div className="mb-3 flex flex-wrap items-center gap-2">
        {onSearch && (
          <SearchBox label={searchLabel} value={searchValue} onChange={onSearch} />
        )}
        {filters}
        {/* Shown only when there is something to clear (Part 7.2). */}
        {isFiltered && (
          <Button variant="ghost" onClick={onClearFilters}>
            Clear filters
          </Button>
        )}
      </div>

      <div className="flex flex-col gap-4 lg:flex-row">
        {aside}

        <div className="min-w-0 flex-1 overflow-hidden rounded-control border border-border bg-surface">
          {isLoading ? (
            <SkeletonRows rows={8} columns={columnCount} />
          ) : isError ? (
            <ErrorState message={errorMessage} onRetry={onRetry} />
          ) : isEmpty ? (
            // Two different nothings: no rows at all, or filters that hide them.
            isFiltered ? (
              <EmptyState
                title="Nothing matches your search."
                actions={
                  <Button variant="secondary" onClick={onClearFilters}>
                    Clear filters
                  </Button>
                }
              />
            ) : (
              emptyState
            )
          ) : (
            <>
              <div className="overflow-x-auto">{children}</div>
              {pagination && <Pagination {...pagination} />}
            </>
          )}
        </div>
      </div>
    </div>
  )
}
