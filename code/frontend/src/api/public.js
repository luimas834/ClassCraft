// The two endpoints a student's browser may call.
//
// Nothing here needs a session. The public page must never ask for anything
// else, or a reader with no account would be sent to the sign-in screen.

import { useQuery } from '@tanstack/react-query'

import { api } from './client.js'

const PUBLIC = 'public'

export function usePublicInfo() {
  return useQuery({
    queryKey: [PUBLIC, 'info'],
    queryFn: () => api.get('/public/info'),
  })
}

export function usePublicRoutine() {
  return useQuery({
    queryKey: [PUBLIC, 'routine'],
    queryFn: () => api.get('/public/routine'),
    // A missing routine is an answer, not a fault, so it is not retried.
    retry: (count, error) => error.status !== 404 && count < 2,
  })
}
