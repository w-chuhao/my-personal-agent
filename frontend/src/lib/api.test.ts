import { describe, expect, it, vi } from 'vitest'
import { createApiClient } from './api'

describe('authenticated API client', () => {
  it('uses the current token and preserves request headers', async () => {
    const fetchMock = vi.fn().mockImplementation(() => Promise.resolve(new Response(JSON.stringify({ reply: 'ok' }), { status: 200 })))
    vi.stubGlobal('fetch', fetchMock)
    const getToken = vi.fn().mockResolvedValueOnce('first').mockResolvedValueOnce('second')
    const client = createApiClient(getToken, 'https://api.example.test/')
    await client.request<{ reply: string }>('/api/chat/message', { headers: { 'Content-Type': 'application/json' } })
    await client.request('/api/summary')
    const first = fetchMock.mock.calls[0]
    expect(first[0]).toBe('https://api.example.test/api/chat/message')
    expect(new Headers(first[1].headers).get('Authorization')).toBe('Bearer first')
    expect(new Headers(first[1].headers).get('Content-Type')).toBe('application/json')
    expect(new Headers(fetchMock.mock.calls[1][1].headers).get('Authorization')).toBe('Bearer second')
  })

  it('does not send a request when no session exists', async () => {
    const fetchMock = vi.fn()
    vi.stubGlobal('fetch', fetchMock)
    const client = createApiClient(async () => null, 'https://api.example.test')
    await expect(client.request('/api/summary')).rejects.toThrow(/sign in/i)
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('reports unsuccessful responses and supports empty responses', async () => {
    const fetchMock = vi.fn().mockResolvedValueOnce(new Response(null, { status: 403 })).mockResolvedValueOnce(new Response(null, { status: 204 }))
    vi.stubGlobal('fetch', fetchMock)
    const client = createApiClient(async () => 'token', 'https://api.example.test')
    await expect(client.request('/api/summary')).rejects.toThrow(/403/)
    await expect(client.request<void>('/api/transactions/1', { method: 'DELETE' })).resolves.toBeUndefined()
  })
})
