export class ApiError extends Error {
  constructor(
    message: string,
    public readonly status: number,
  ) {
    super(message)
    this.name = 'ApiError'
  }
}
export interface RequestOptions {
  method?: string
  token?: string
  body?: unknown
  signal?: AbortSignal
}
export async function apiRequest<T>(
  path: string,
  options: RequestOptions = {},
): Promise<T> {
  const headers = new Headers({ Accept: 'application/json' })
  if (options.token) headers.set('Authorization', `Bearer ${options.token}`)
  if (options.body !== undefined)
    headers.set('Content-Type', 'application/json')
  let response: Response
  try {
    response = await fetch(`/api${path}`, {
      method: options.method ?? 'GET',
      headers,
      body:
        options.body === undefined ? undefined : JSON.stringify(options.body),
      signal: options.signal,
      credentials: 'omit',
    })
  } catch (error) {
    if (error instanceof DOMException && error.name === 'AbortError')
      throw error
    throw new ApiError(
      'Unable to connect. Check your connection and try again.',
      0,
    )
  }
  if (response.status === 204) return undefined as T
  const data: unknown = await response.json().catch(() => null)
  if (!response.ok) {
    const detail =
      data && typeof data === 'object' && 'detail' in data ? data.detail : null
    let message = `Request failed (${response.status}). Please try again.`
    if (typeof detail === 'string') message = detail
    if (Array.isArray(detail))
      message = detail
        .map(
          (item: { loc?: unknown[]; msg?: string }) =>
            `${item.loc?.filter((part) => part !== 'body' && part !== 'query').join('.') || 'Input'}: ${item.msg || 'Invalid value'}`,
        )
        .join('; ')
    throw new ApiError(message, response.status)
  }
  return data as T
}
export const errorMessage = (error: unknown) =>
  error instanceof ApiError
    ? error.message
    : 'Something went wrong. Please try again.'
