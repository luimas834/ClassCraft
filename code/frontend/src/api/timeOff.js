// When a teacher, a room or a class cannot be used (Part 6.6).
//
// One owner's whole week is read and written at once: the server replaces
// every saved cell in one transaction, so a half-saved grid cannot exist.

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { api } from './client.js'

const TIME_OFF = 'time-off'

export function useTimeOff(owner, id) {
  return useQuery({
    queryKey: [TIME_OFF, owner, id],
    queryFn: () => api.get('/time-off', { query: { owner, id } }),
    // Nothing to read until somebody is chosen on the left.
    enabled: Boolean(owner && id),
  })
}

export function useTimeOffSummary(owner) {
  return useQuery({
    queryKey: [TIME_OFF, 'summary', owner],
    queryFn: () => api.get('/time-off/summary', { query: { owner } }),
  })
}

export function useSaveTimeOff() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ owner, id, cells }) =>
      api.put('/time-off', { cells }, { query: { owner, id } }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [TIME_OFF] })
      // Availability is a hard rule, so a routine may now break it.
      queryClient.invalidateQueries({ queryKey: ['routines'] })
      queryClient.invalidateQueries({ queryKey: ['rules'] })
    },
  })
}
