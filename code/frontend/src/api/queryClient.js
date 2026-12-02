// How TanStack Query behaves everywhere in the app.
//
// TanStack Query keeps the answers of GET requests for a short while, gives
// every screen its loading and error flags, and reloads a list after a change.

import { QueryClient } from '@tanstack/react-query'

import { ApiError } from './client.js'

export function createQueryClient() {
  return new QueryClient({
    defaultOptions: {
      queries: {
        // A reading request may be tried once more; a lost packet then costs
        // nothing. 404 and 403 are answers, not accidents, so they are kept.
        retry: (attempt, error) => {
          if (error instanceof ApiError && error.status >= 400 && error.status < 500) {
            return false
          }
          return attempt < 1
        },
        // Part of IT-07: an answer counts as fresh for 30 seconds, so moving
        // between screens does not ask the same question again.
        staleTime: 30_000,
        refetchOnWindowFocus: false,
      },
      mutations: {
        // A write is never repeated by itself: saving a teacher twice would
        // create two of them.
        retry: 0,
      },
    },
  })
}
