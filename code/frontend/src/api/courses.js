// The course list and form (Part 6.5).
//
// The endpoints are added by IT-14 together with the classes and the period
// grid. The shapes here are the ones Part 6.5 fixes, so this screen works as
// soon as that iteration is merged.

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { api } from './client.js'

const KEY = 'courses'

export function useCourses(query) {
  return useQuery({
    queryKey: [KEY, query],
    queryFn: () => api.get('/courses', { query }),
  })
}

function useCourseWrite(write) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: write,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: [KEY] }),
  })
}

export function useCreateCourse() {
  return useCourseWrite((body) => api.post('/courses', body))
}

export function useUpdateCourse() {
  return useCourseWrite(({ id, ...body }) => api.patch(`/courses/${id}`, body))
}

export function useDeleteCourse() {
  return useCourseWrite((id) => api.delete(`/courses/${id}`))
}
