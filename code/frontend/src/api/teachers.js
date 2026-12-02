// The teacher list and form, as TanStack Query hooks (Part 6.5).
//
// A screen calls these and never fetch. After a change the list is marked
// stale, so the table reloads itself.

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { api } from './client.js'

const KEY = 'teachers'

export function teachersKey(query) {
  return [KEY, query]
}

export function useTeachers(query) {
  return useQuery({
    queryKey: teachersKey(query),
    queryFn: () => api.get('/teachers', { query }),
  })
}

// Every write ends the same way: forget every teacher list we hold.
function useTeacherWrite(write) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: write,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: [KEY] }),
  })
}

export function useCreateTeacher() {
  return useTeacherWrite((body) => api.post('/teachers', body))
}

export function useUpdateTeacher() {
  return useTeacherWrite(({ id, ...body }) => api.patch(`/teachers/${id}`, body))
}

export function useDeleteTeacher() {
  return useTeacherWrite((id) => api.delete(`/teachers/${id}`))
}
