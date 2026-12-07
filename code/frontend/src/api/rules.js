// The rules screen reads and changes rules through these (Part 6.8).
//
// Each switch saves by itself, so the hook puts the new value on screen at
// once and only then tells the server. If the server refuses, the value goes
// back to what it was: a switch that stays where it was put while the save
// quietly failed would be a lie about what the next generation will do.

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { api } from './client.js'

const KEY = 'rules'

export const rulesKey = [KEY]

export function useRules() {
  return useQuery({
    queryKey: rulesKey,
    queryFn: () => api.get('/rules'),
  })
}

export function useUpdateRule() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ code, ...body }) => api.patch(`/rules/${code}`, body),

    // Put the change on screen before the request leaves, and keep what was
    // there so it can be put back.
    onMutate: async ({ code, ...body }) => {
      await queryClient.cancelQueries({ queryKey: rulesKey })
      const before = queryClient.getQueryData(rulesKey)

      queryClient.setQueryData(rulesKey, (held) => (held ? withRule(held, code, body) : held))

      return { before }
    },

    onError: (_error, _variables, context) => {
      if (context && context.before) {
        queryClient.setQueryData(rulesKey, context.before)
      }
    },

    // Whatever happened, read the rules again: the server is the one that
    // knows what is stored.
    onSettled: () => queryClient.invalidateQueries({ queryKey: rulesKey }),
  })
}

export function useResetRules() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: () => api.post('/rules/reset'),
    onSuccess: (fresh) => queryClient.setQueryData(rulesKey, fresh),
  })
}

/** One rule changed inside the answer we are holding, leaving the rest alone. */
function withRule(held, code, change) {
  const patch = (list) =>
    list.map((rule) => (rule.code === code ? { ...rule, ...change } : rule))

  return {
    ...held,
    switches: patch(held.switches ?? []),
    preferences: patch(held.preferences ?? []),
  }
}
