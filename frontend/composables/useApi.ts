import type { FetchOptions } from 'ofetch'

export function useApi() {
  const config = useRuntimeConfig()
  const baseURL = config.public.apiBase

  function getToken(): string | null {
    if (import.meta.client) {
      return localStorage.getItem('access_token')
    }
    return null
  }

  function setTokens(access: string, refresh: string) {
    localStorage.setItem('access_token', access)
    localStorage.setItem('refresh_token', refresh)
  }

  function clearTokens() {
    localStorage.removeItem('access_token')
    localStorage.removeItem('refresh_token')
  }

  async function request<T>(url: string, opts: FetchOptions = {}): Promise<T> {
    const token = getToken()
    const headers: Record<string, string> = {
      ...(opts.headers as Record<string, string> || {}),
    }

    if (token) {
      headers['Authorization'] = `Bearer ${token}`
    }

    return $fetch<T>(url, {
      baseURL,
      ...opts,
      headers,
      async onResponseError({ response }) {
        if (response.status === 401) {
          // TODO: attempt token refresh before clearing
          clearTokens()
        }
      },
    })
  }

  return {
    get: <T>(url: string, opts?: FetchOptions) => request<T>(url, { ...opts, method: 'GET' }),
    post: <T>(url: string, body?: unknown, opts?: FetchOptions) =>
      request<T>(url, { ...opts, method: 'POST', body: body as FetchOptions['body'] }),
    put: <T>(url: string, body?: unknown, opts?: FetchOptions) =>
      request<T>(url, { ...opts, method: 'PUT', body: body as FetchOptions['body'] }),
    del: <T>(url: string, opts?: FetchOptions) => request<T>(url, { ...opts, method: 'DELETE' }),
    setTokens,
    clearTokens,
    getToken,
  }
}
