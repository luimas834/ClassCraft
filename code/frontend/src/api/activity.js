import { useQuery } from '@tanstack/react-query'

import { api } from './client.js'

export function useActivity(filters) {
  return useQuery({
    queryKey: ['activity', filters],
    queryFn: () => api.get('/activity', { query: filters }),
  })
}
