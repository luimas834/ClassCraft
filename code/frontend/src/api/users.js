// Accounts: the list, the one-by-one form and the bulk flow (Part 6.2).
//
// A temporary password comes back from the server once and is never asked for
// again. These hooks hand it straight to the caller and keep no copy, so the
// only place it ever exists in the browser is the state of the dialog that
// shows it.

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { api } from './client.js'

const KEY = 'users'

export function usersKey(query) {
  return [KEY, query]
}

export function useUsers(query) {
  return useQuery({
    queryKey: usersKey(query),
    queryFn: () => api.get('/users', { query }),
  })
}

// Every write ends the same way: forget every account list we hold, and the
// teacher lists too, because a teacher's row shows whether it has an account.
function useUserWrite(write) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: write,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [KEY] })
      queryClient.invalidateQueries({ queryKey: ['teachers'] })
    },
  })
}

export function useCreateUser() {
  return useUserWrite((body) => api.post('/users', body))
}

export function useUpdateUser() {
  return useUserWrite(({ id, ...body }) => api.patch(`/users/${id}`, body))
}

export function useResetPassword() {
  return useUserWrite((id) => api.post(`/users/${id}/reset-password`))
}

export function useCreateTeacherAccounts() {
  return useUserWrite((body) => api.post('/users/bulk-teachers', body))
}
