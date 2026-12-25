import { getIdToken } from './firebase'

export function createApiClient(getToken: () => Promise<string | null>, baseUrl: string) {
  const origin = baseUrl.replace(/\/$/, '')
  return {
    async request<T = unknown>(path: string, options: RequestInit = {}): Promise<T> {
      if (!path.startsWith('/') || path.startsWith('//')) throw new Error('Invalid API path')
      const token = await getToken()
      if (!token) throw new Error('Please sign in to continue')
      const headers = new Headers(options.headers)
      headers.set('Authorization', `Bearer ${token}`)
      const response = await fetch(`${origin}${path}`, { ...options, headers })
      if (!response.ok) throw new Error(`API request failed (${response.status})`)
      if (response.status === 204) return undefined as T
      return response.json() as Promise<T>
    },
  }
}

export const api = createApiClient(getIdToken, import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000')
