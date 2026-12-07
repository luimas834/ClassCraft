// Routine versions: the list, one whole routine, and what can be done to it.

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { api } from './client.js'

const ROUTINES = 'routines'

export function useRoutines() {
  return useQuery({
    queryKey: [ROUTINES],
    queryFn: () => api.get('/routines'),
  })
}

export function useRoutine(id) {
  return useQuery({
    queryKey: [ROUTINES, String(id)],
    queryFn: () => api.get(`/routines/${id}`),
    enabled: Boolean(id),
  })
}

export function useCreateRoutine() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ name, copyOf = null }) => api.post('/routines', { name, copy_of: copyOf }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: [ROUTINES] }),
  })
}

export function useRenameRoutine() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, name }) => api.patch(`/routines/${id}`, { name }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: [ROUTINES] }),
  })
}

export function useDeleteRoutine() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id }) => api.delete(`/routines/${id}`),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: [ROUTINES] }),
  })
}

export function usePublishRoutine() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id }) => api.post(`/routines/${id}/publish`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [ROUTINES] })
      // The dashboard and the public page both change the moment this works.
      queryClient.invalidateQueries({ queryKey: ['dashboard'] })
    },
  })
}
