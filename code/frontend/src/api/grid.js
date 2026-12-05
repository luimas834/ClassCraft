// The period grid: the days of the week and the periods of a day (Part 6.4).
//
// The days and the periods are each written as a whole list, because their
// order is their meaning: the server renumbers from the order it receives.

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { api } from './client.js'

const GRID = 'grid'

export function useGrid() {
  return useQuery({
    queryKey: [GRID],
    queryFn: () => api.get('/grid'),
  })
}

function useGridWrite(write) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: write,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [GRID] })
      // A changed grid changes which lessons fit and which cards are placed.
      queryClient.invalidateQueries({ queryKey: ['lessons'] })
      queryClient.invalidateQueries({ queryKey: ['routines'] })
    },
  })
}

export function useSaveDays() {
  return useGridWrite((days) => api.put('/grid/days', days))
}

export function useSavePeriods() {
  return useGridWrite((periods) => api.put('/grid/periods', periods))
}
