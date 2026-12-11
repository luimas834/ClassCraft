// The lessons, their cards, and the slots a card is pinned to (Part 6.6).
//
// A lesson is written whole, the same way a class is: the form sends the
// course, the audiences, the teachers and the room need in one request.

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { api } from './client.js'

const LESSONS = 'lessons'

export function useLessons(query) {
  return useQuery({
    queryKey: [LESSONS, query],
    queryFn: () => api.get('/lessons', { query }),
  })
}

function useLessonWrite(write) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: write,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [LESSONS] })
      // Changing a lesson changes how many cards every routine has to place.
      queryClient.invalidateQueries({ queryKey: ['routines'] })
      queryClient.invalidateQueries({ queryKey: ['rules'] })
    },
  })
}

export function useCreateLesson() {
  return useLessonWrite((body) => api.post('/lessons', body))
}

export function useUpdateLesson() {
  return useLessonWrite(({ id, ...body }) => api.put(`/lessons/${id}`, body))
}

export function useDeleteLesson() {
  return useLessonWrite((id) => api.delete(`/lessons/${id}`))
}

export function useConfirmLesson() {
  return useLessonWrite((id) => api.post(`/lessons/${id}/confirm`))
}

export function useFixCard() {
  return useLessonWrite(({ cardId, ...body }) => api.put(`/cards/${cardId}/fixed`, body))
}

export function useUnfixCard() {
  return useLessonWrite((cardId) => api.delete(`/cards/${cardId}/fixed`))
}
