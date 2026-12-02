// Keeps a list screen's view in the address bar.
//
// Part 7.2 asks that search, sorting, the page number and the filters survive a
// reload and travel in a shared link, so they live in the query string and not
// in React state. Typing is held back for 300 ms, so one letter is not one
// request.

import { useCallback, useEffect, useMemo, useState } from 'react'
import { useSearchParams } from 'react-router-dom'

const TYPING_DELAY = 300
const DEFAULT_PAGE_SIZE = 25

export const PAGE_SIZES = [25, 50, 100]

/** Read and change the four list questions plus this screen's filters.
 *
 * `filters` is the list of filter names this screen offers, for example
 * ['is_external', 'is_active'].
 */
export function useListQuery({ filters = [], defaultSort } = {}) {
  const [params, setParams] = useSearchParams()

  const search = params.get('search') ?? ''
  const page = Number(params.get('page') ?? 1)
  const pageSize = Number(params.get('page_size') ?? DEFAULT_PAGE_SIZE)
  const sort = params.get('sort') ?? defaultSort ?? null

  // What is in the box right now, which runs ahead of the address.
  const [typed, setTyped] = useState(search)

  // The address can change without typing: the back button, or a shared link.
  useEffect(() => {
    setTyped(search)
  }, [search])

  // Change the address, always keeping the other values.
  const change = useCallback(
    (updates) => {
      setParams(
        (was) => {
          const next = new URLSearchParams(was)
          Object.entries(updates).forEach(([key, value]) => {
            if (value === null || value === undefined || value === '') {
              next.delete(key)
            } else {
              next.set(key, String(value))
            }
          })
          return next
        },
        { replace: true },
      )
    },
    [setParams],
  )

  // After the typing stops, the text reaches the address and the request runs.
  useEffect(() => {
    if (typed === search) {
      return undefined
    }
    const timer = setTimeout(() => {
      change({ search: typed, page: null })
    }, TYPING_DELAY)
    return () => clearTimeout(timer)
  }, [change, search, typed])

  const chosenFilters = useMemo(() => {
    const picked = {}
    filters.forEach((name) => {
      const value = params.get(name)
      if (value !== null && value !== '') {
        picked[name] = value
      }
    })
    return picked
    // The filter names are fixed for a screen, so the joined text is enough.
  }, [filters.join(','), params])

  const setFilter = useCallback(
    (name, value) => change({ [name]: value, page: null }),
    [change],
  )

  const setSort = useCallback(
    (column) => {
      // Clicking the same title again turns the order around.
      const next = sort === column ? `-${column}` : column
      change({ sort: next, page: null })
    },
    [change, sort],
  )

  const clearFilters = useCallback(() => {
    const emptied = { search: null, page: null }
    filters.forEach((name) => {
      emptied[name] = null
    })
    setTyped('')
    change(emptied)
    // Same reason as above.
  }, [change, filters.join(',')])

  // "Clear filters" is only shown when there is something to clear.
  const isFiltered = Boolean(search) || Object.keys(chosenFilters).length > 0

  return {
    // What goes to the API, in the names of Part 6.1.
    query: { page, page_size: pageSize, search: search || undefined, sort: sort || undefined, ...chosenFilters },
    typed,
    setTyped,
    search,
    sort,
    page,
    pageSize,
    filters: chosenFilters,
    isFiltered,
    setFilter,
    setSort,
    setPage: (next) => change({ page: next }),
    setPageSize: (next) => change({ page_size: next, page: null }),
    clearFilters,
  }
}
