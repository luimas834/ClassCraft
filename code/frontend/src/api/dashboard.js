// Everything the dashboard draws, in one request.
//
// The six steps and their states are worked out by the server, so the
// checklist can never disagree with what is actually stored.

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { api } from './client.js'

const DASHBOARD = 'dashboard'

export function useDashboard() {
  return useQuery({
    queryKey: [DASHBOARD],
    queryFn: () => api.get('/dashboard'),
  })
}

export function useSettings() {
  return useQuery({
    queryKey: ['settings'],
    queryFn: () => api.get('/settings'),
  })
}

export function useSaveSettings() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (changes) => api.patch('/settings', changes),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['settings'] })
      queryClient.invalidateQueries({ queryKey: [DASHBOARD] })
    },
  })
}
