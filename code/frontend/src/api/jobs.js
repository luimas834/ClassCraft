// Background solver jobs: start one, watch it, stop it.
//
// A generation runs in the worker, so the browser learns how far it has got
// by asking the job row once a second. That is what useActiveJob does, and it
// is why the member can leave the Generate screen without losing the run.

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { api } from './client.js'

const JOBS = 'jobs'

// How often to ask while something is happening, and while nothing is.
const WHILE_RUNNING = 1000
const WHILE_IDLE = 10000

export const RUNNING_STATUSES = ['queued', 'running']

export function useActiveJob() {
  return useQuery({
    queryKey: [JOBS, 'active'],
    queryFn: () => api.get('/jobs/active'),
    refetchInterval: (query) => {
      const job = query.state.data
      return job && RUNNING_STATUSES.includes(job.status) ? WHILE_RUNNING : WHILE_IDLE
    },
  })
}

export function useRecentJobs() {
  return useQuery({
    queryKey: [JOBS, 'recent'],
    queryFn: () => api.get('/jobs', { query: { page_size: 5 } }),
  })
}

export function useStartJob() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ timeLimitSeconds, usePreferences = true, baseVersionId = null }) =>
      api.post('/jobs', {
        kind: 'generate',
        time_limit_seconds: timeLimitSeconds,
        use_preferences: usePreferences,
        base_version_id: baseVersionId,
      }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: [JOBS] }),
  })
}

export function useStopJob() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, mode }) => api.post(`/jobs/${id}/stop`, { mode }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: [JOBS] }),
  })
}
