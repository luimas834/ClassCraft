// Background solver jobs: start one, watch it, stop it.
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from './client.js'

const JOBS = 'jobs'
const WHILE_RUNNING = 1000
const WHILE_IDLE = 10000

export const RUNNING_STATUSES = ['queued', 'running']

export function useActiveJob() {
  return useQuery({
    queryKey: [JOBS, 'active'],
    queryFn: () => api.get('/jobs/active'),
    refetchInterval: (query) => {
      const job = query.state.data
      return job && RUNNING_STATUSES.includes(job.status)
        ? WHILE_RUNNING
        : WHILE_IDLE
    },
  })
}

export function useRecentJobs() {
  return useQuery({
    queryKey: [JOBS, 'recent'],
    queryFn: () => api.get('/jobs', { query: { page_size: 5 } }),
  })
}

export function useJob(jobId) {
  return useQuery({
    queryKey: [JOBS, Number(jobId)],
    queryFn: () => api.get(`/jobs/${jobId}`),
    enabled: Boolean(jobId),
    refetchInterval: (query) => {
      const job = query.state.data
      return job && RUNNING_STATUSES.includes(job.status)
        ? WHILE_RUNNING
        : false
    },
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

export function useStartExplainJob() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ timeLimitSeconds, baseVersionId = null }) =>
      api.post('/jobs', {
        kind: 'explain',
        time_limit_seconds: timeLimitSeconds,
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