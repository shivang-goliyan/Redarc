type HttpMethod = 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE'

export function useApi() {
  const config = useRuntimeConfig()
  const baseURL = config.public.apiBase as string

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

  async function request<T>(
    url: string,
    method: HttpMethod = 'GET',
    body?: unknown,
  ): Promise<T> {
    const token = getToken()
    const headers: Record<string, string> = {}

    if (token) {
      headers['Authorization'] = `Bearer ${token}`
    }

    return $fetch<T>(url, {
      baseURL,
      method,
      body: body as Record<string, unknown>,
      headers,
      async onResponseError({ response }) {
        if (response.status === 401) {
          // TODO: attempt token refresh before clearing
          clearTokens()
          navigateTo('/login')
        }
      },
    })
  }

  return {
    get: <T>(url: string) => request<T>(url, 'GET'),
    post: <T>(url: string, body?: unknown) => request<T>(url, 'POST', body),
    put: <T>(url: string, body?: unknown) => request<T>(url, 'PUT', body),
    patch: <T>(url: string, body?: unknown) => request<T>(url, 'PATCH', body),
    del: <T>(url: string) => request<T>(url, 'DELETE'),
    setTokens,
    clearTokens,
    getToken,
  }
}
