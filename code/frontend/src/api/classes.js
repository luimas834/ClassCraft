// The classes, with the divisions and groups they are split into (Part 6.5).
//
// A class is written whole: the form sends the class and every division and
// group in one request, so the server can keep them consistent in one
// transaction. That is why this file has a PUT and no group endpoints.

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { api } from './client.js'

const CLASSES = 'classes'

export function useClasses(query) {
  return useQuery({
    queryKey: [CLASSES, query],
    queryFn: () => api.get('/classes', { query }),
  })
}

/** Every class, for the pickers of the Lessons and Time off screens. */
export function useAllClasses() {
  return useQuery({
    queryKey: [CLASSES, 'all'],
    queryFn: () => api.get('/classes', { query: { page_size: 100 } }),
    select: (page) => page.items,
  })
}

function useClassWrite(write) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: write,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: [CLASSES] }),
  })
}

export function useCreateClass() {
  return useClassWrite((body) => api.post('/classes', body))
}

export function useUpdateClass() {
  return useClassWrite(({ id, ...body }) => api.put(`/classes/${id}`, body))
}

export function useDeleteClass() {
  return useClassWrite((id) => api.delete(`/classes/${id}`))
}
