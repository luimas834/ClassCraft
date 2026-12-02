import { afterEach, describe, expect, it, vi } from 'vitest'

import { ApiError, api, onUnauthorized } from './client.js'

// Answers the next fetch with a status and a body, as the backend would.
function answerWith(status, body) {
  vi.stubGlobal(
    'fetch',
    vi.fn().mockResolvedValue({
      ok: status >= 200 && status < 300,
      status,
      json: async () => body,
    }),
  )
}

afterEach(() => {
  vi.unstubAllGlobals()
  onUnauthorized(null)
})

describe('the API client', () => {
  it('asks the address under /api/v1 and sends the cookie', async () => {
    answerWith(200, { items: [] })

    await api.get('/teachers')

    expect(fetch).toHaveBeenCalledWith(
      '/api/v1/teachers',
      expect.objectContaining({ method: 'GET', credentials: 'include' }),
    )
  })

  it('puts the list questions in the address and leaves out the empty ones', async () => {
    answerWith(200, { items: [] })

    await api.get('/teachers', { query: { page: 2, search: 'ajw', is_active: '' } })

    expect(fetch.mock.calls[0][0]).toBe('/api/v1/teachers?page=2&search=ajw')
  })

  it('turns the error body of Part 3.2 into an ApiError with its fields', async () => {
    answerWith(422, {
      error: {
        code: 'validation_error',
        message: 'Please fix the marked fields.',
        fields: { code: 'This code is already used.' },
      },
    })

    const failure = await api.post('/teachers', { code: 'AA' }).catch((error) => error)

    expect(failure).toBeInstanceOf(ApiError)
    expect(failure.status).toBe(422)
    expect(failure.code).toBe('validation_error')
    expect(failure.message).toBe('Please fix the marked fields.')
    expect(failure.fields.code).toBe('This code is already used.')
  })

  it('still gives a sentence when the answer is not our JSON', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({
        ok: false,
        status: 500,
        json: async () => {
          throw new Error('not JSON')
        },
      }),
    )

    const failure = await api.get('/teachers').catch((error) => error)

    expect(failure.code).toBe('server_error')
    expect(failure.message).toBe('Something went wrong. Please try again.')
  })

  it('says the server could not be reached when fetch itself fails', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new Error('offline')))

    const failure = await api.get('/teachers').catch((error) => error)

    expect(failure.status).toBe(0)
    expect(failure.message).toBe('Could not reach the server. Check your connection.')
  })

  it('reads nothing from a 204 answer', async () => {
    answerWith(204, null)

    await expect(api.delete('/teachers/1')).resolves.toBeNull()
  })

  it('tells the app when a session has ended', async () => {
    const handler = vi.fn()
    onUnauthorized(handler)
    answerWith(401, { error: { code: 'not_authenticated', message: 'Please sign in.' } })

    await api.get('/teachers').catch(() => {})

    expect(handler).toHaveBeenCalledTimes(1)
  })

  it('does not call that handler for a wrong password at sign-in', async () => {
    const handler = vi.fn()
    onUnauthorized(handler)
    answerWith(401, {
      error: { code: 'invalid_credentials', message: 'Email or password is wrong.' },
    })

    await api.post('/auth/login', { email: 'a@b.c', password: 'wrong' }).catch(() => {})

    expect(handler).not.toHaveBeenCalled()
  })
})
