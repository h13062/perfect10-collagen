// Thin fetch wrapper. Attaches the JWT, normalizes errors, and provides an
// "optional" GET that treats 404 as "nothing here" rather than an error
// (see the project brief - optional related data is not an exception).

const BASE_URL = import.meta.env.VITE_API_BASE_URL ?? ''
const TOKEN_KEY = 'collagen_crm_token'

export function getToken(): string | null {
  try {
    return localStorage.getItem(TOKEN_KEY)
  } catch {
    return null
  }
}

export function setToken(token: string | null): void {
  try {
    if (token) localStorage.setItem(TOKEN_KEY, token)
    else localStorage.removeItem(TOKEN_KEY)
  } catch {
    /* storage unavailable - session-only auth still works in memory */
  }
}

// The auth layer registers a handler so a 401 anywhere ends the session cleanly.
let onUnauthorized: (() => void) | null = null
export function setUnauthorizedHandler(fn: (() => void) | null): void {
  onUnauthorized = fn
}

export class ApiError extends Error {
  status: number
  detail: unknown

  constructor(status: number, message: string, detail?: unknown) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.detail = detail
  }
}

/** FastAPI errors are `{detail: string}` or, for validation, `{detail: [{loc, msg}]}`. */
function messageFromDetail(detail: unknown, status: number): string {
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail) && detail.length > 0) {
    const first = detail[0] as { loc?: unknown[]; msg?: string }
    const field = Array.isArray(first.loc) ? first.loc[first.loc.length - 1] : undefined
    return field ? `${field}: ${first.msg ?? 'invalid'}` : (first.msg ?? `Request failed (${status})`)
  }
  return `Request failed (${status})`
}

type Method = 'GET' | 'POST' | 'PATCH' | 'PUT' | 'DELETE'

interface RequestOptions {
  method?: Method
  body?: unknown
  params?: Record<string, string | number | boolean | null | undefined>
}

function buildUrl(path: string, params?: RequestOptions['params']): string {
  const url = new URL(`${BASE_URL}${path}`, window.location.origin)
  if (params) {
    for (const [key, value] of Object.entries(params)) {
      if (value !== null && value !== undefined && value !== '') {
        url.searchParams.set(key, String(value))
      }
    }
  }
  return url.pathname + url.search
}

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = 'GET', body, params } = options
  const headers: Record<string, string> = {}
  const token = getToken()
  if (token) headers.Authorization = `Bearer ${token}`
  if (body !== undefined) headers['Content-Type'] = 'application/json'

  const res = await fetch(buildUrl(path, params), {
    method,
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
  })

  if (res.status === 204) return undefined as T

  let payload: unknown = null
  const text = await res.text()
  if (text) {
    try {
      payload = JSON.parse(text)
    } catch {
      payload = text
    }
  }

  if (!res.ok) {
    const detail =
      payload && typeof payload === 'object' && 'detail' in payload
        ? (payload as { detail: unknown }).detail
        : payload
    // A 401 on anything other than the login call itself means the session is
    // gone (expired / deactivated) - tear it down.
    if (res.status === 401 && !path.endsWith('/auth/login')) onUnauthorized?.()
    throw new ApiError(res.status, messageFromDetail(detail, res.status), detail)
  }

  return payload as T
}

export const api = {
  get: <T>(path: string, params?: RequestOptions['params']) =>
    request<T>(path, { params }),
  post: <T>(path: string, body?: unknown) => request<T>(path, { method: 'POST', body }),
  put: <T>(path: string, body?: unknown) => request<T>(path, { method: 'PUT', body }),
  patch: <T>(path: string, body?: unknown) => request<T>(path, { method: 'PATCH', body }),
  delete: <T>(path: string) => request<T>(path, { method: 'DELETE' }),
}

/** GET that resolves to null on 404 instead of throwing. */
export async function apiGetOptional<T>(
  path: string,
  params?: RequestOptions['params'],
): Promise<T | null> {
  try {
    return await request<T>(path, { params })
  } catch (err) {
    if (err instanceof ApiError && err.status === 404) return null
    throw err
  }
}

/**
 * GET a binary response (e.g. a QR SVG) with the same auth header as everything
 * else. A plain `<img src="/api/...">` can't carry an Authorization header, so
 * anything under `/api` that isn't public JSON has to go through here and be
 * turned into an object URL - see lib/useAuthedImage.ts.
 */
export async function fetchBlob(path: string): Promise<Blob> {
  const headers: Record<string, string> = {}
  const token = getToken()
  if (token) headers.Authorization = `Bearer ${token}`

  const res = await fetch(buildUrl(path), { headers })
  if (!res.ok) {
    if (res.status === 401) onUnauthorized?.()
    let detail: unknown = null
    try {
      detail = await res.json()
    } catch {
      /* body wasn't JSON (or was empty) - fall back to the status text below */
    }
    const message =
      detail && typeof detail === 'object' && 'detail' in detail
        ? messageFromDetail((detail as { detail: unknown }).detail, res.status)
        : `Request failed (${res.status})`
    throw new ApiError(res.status, message, detail)
  }
  return res.blob()
}
