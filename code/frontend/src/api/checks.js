// Check data: the quick tests that run before a generation (Part 6.8).

import { useMutation, useQueryClient } from '@tanstack/react-query'

import { api } from './client.js'

export function useRunChecks() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: () => api.post('/checks/run'),
    // The dashboard's fourth step reads the answer, so it is now stale.
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['dashboard'] }),
  })
}
