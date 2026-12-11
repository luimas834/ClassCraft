import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { api } from './client.js'

export const settingsKey = ['settings']

export function useSettings() {
  return useQuery({
    queryKey: settingsKey,
    queryFn: () => api.get('/settings'),
  })
}

export function useUpdateSettings() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (body) => api.patch('/settings', body),
    onSuccess: (fresh) => {
      queryClient.setQueryData(settingsKey, fresh)
      queryClient.invalidateQueries({ queryKey: ['public', 'info'] })
      queryClient.invalidateQueries({ queryKey: ['dashboard'] })
    },
  })
}
