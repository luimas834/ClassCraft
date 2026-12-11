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


// Editor requests are cached by card and revision: one options request per drag.
export const cardOptionsKey = (versionId, cardId, revision) =>
  [ROUTINES, String(versionId), 'options', String(cardId), revision]

export function cardOptionsQuery(versionId, cardId, revision) {
  return {
    queryKey: cardOptionsKey(versionId, cardId, revision),
    queryFn: () => api.get(`/routines/${versionId}/cards/${cardId}/options`),
    staleTime: Infinity,
  }
}

export function useCardOptions(versionId, cardId, revision) {
  return useQuery({
    ...cardOptionsQuery(versionId, cardId, revision),
    enabled: false,
    staleTime: Infinity,
  })
}

export function useMoveCard(versionId) {
  const queryClient = useQueryClient()
  const routineKey = [ROUTINES, String(versionId)]

  return useMutation({
    mutationFn: ({ cardId, revision, dayId, periodId, roomId = null, force = false }) =>
      api.put(`/routines/${versionId}/placements/${cardId}`, {
        revision,
        day_id: dayId,
        period_id: periodId,
        room_id: roomId,
        force,
      }),
    onMutate: async ({ cardId, revision, dayId, periodId, roomId }) => {
      await queryClient.cancelQueries({ queryKey: routineKey })
      const before = queryClient.getQueryData(routineKey)
      if (before) {
        queryClient.setQueryData(routineKey, {
          ...before,
          cards: before.cards.map((card) =>
            card.card_id === cardId
              ? { ...card, placement: { ...card.placement, day_id: dayId, period_id: periodId,
                  room_id: roomId ?? card.placement?.room_id } }
              : card,
          ),
        })
      }
      return { before, revision }
    },
    onError: (_error, _variables, context) => {
      if (context?.before) queryClient.setQueryData(routineKey, context.before)
    },
    onSuccess: (result) => {
      queryClient.setQueryData(routineKey, (held) => held ? {
        ...held,
        version: { ...held.version, revision: result.revision },
        problems: result.problems ?? held.problems,
      } : held)
    },
    onSettled: () => queryClient.invalidateQueries({ queryKey: routineKey }),
  })
}


export function useUnplaceCard(versionId) {
  const queryClient = useQueryClient()
  const routineKey = [ROUTINES, String(versionId)]
  return useMutation({
    mutationFn: ({ cardId, revision }) =>
      api.delete(`/routines/${versionId}/placements/${cardId}`, { query: { revision } }),
    onMutate: async ({ cardId }) => {
      await queryClient.cancelQueries({ queryKey: routineKey })
      const before = queryClient.getQueryData(routineKey)
      if (before) {
        queryClient.setQueryData(routineKey, {
          ...before,
          cards: before.cards.map((card) =>
            card.card_id === cardId ? { ...card, placement: null } : card,
          ),
        })
      }
      return { before }
    },
    onError: (_error, _variables, context) => {
      if (context?.before) queryClient.setQueryData(routineKey, context.before)
    },
    onSuccess: (result) => {
      queryClient.setQueryData(routineKey, (held) => held ? {
        ...held,
        version: { ...held.version, revision: result.revision },
        problems: result.problems ?? held.problems,
      } : held)
    },
    onSettled: () => queryClient.invalidateQueries({ queryKey: routineKey }),
  })
}

export function useLockCard(versionId) {
  const queryClient = useQueryClient()
  const routineKey = [ROUTINES, String(versionId)]
  return useMutation({
    mutationFn: ({ cardId, revision, locked }) =>
      api.post(`/routines/${versionId}/placements/${cardId}/lock`, { revision, locked }),
    onMutate: async ({ cardId, locked }) => {
      await queryClient.cancelQueries({ queryKey: routineKey })
      const before = queryClient.getQueryData(routineKey)
      if (before) {
        queryClient.setQueryData(routineKey, {
          ...before,
          cards: before.cards.map((card) =>
            card.card_id === cardId && card.placement
              ? { ...card, placement: { ...card.placement, locked } }
              : card,
          ),
        })
      }
      return { before }
    },
    onError: (_error, _variables, context) => {
      if (context?.before) queryClient.setQueryData(routineKey, context.before)
    },
    onSuccess: (result) => {
      queryClient.setQueryData(routineKey, (held) => held ? {
        ...held,
        version: { ...held.version, revision: result.revision },
      } : held)
    },
    onSettled: () => queryClient.invalidateQueries({ queryKey: routineKey }),
  })
}

export function useRoutineCompare(a, b) {
  return useQuery({
    queryKey: [ROUTINES, 'compare', String(a), String(b)],
    queryFn: () => api.get('/routines/compare', { query: { a, b } }),
    enabled: Boolean(a && b && a !== b),
  })
}
