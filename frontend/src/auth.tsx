import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
} from 'react'
import type { ReactNode } from 'react'
import { ApiError, apiRequest } from './api'
import type { RequestOptions } from './api'
export interface Identity {
  id: number
  role: 'customer' | 'admin'
}
interface Session {
  token: string
  user: Identity
  expiresAt: number
}
interface AuthValue {
  session: Session | null
  notice: string
  login: (email: string, password: string) => Promise<void>
  logout: (message?: string) => void
}
const AuthContext = createContext<AuthValue | null>(null)
export function tokenExpiration(token: string): number {
  try {
    const payload = token.split('.')[1].replace(/-/g, '+').replace(/_/g, '/')
    const { exp } = JSON.parse(atob(payload)) as { exp: unknown }
    if (typeof exp !== 'number' || !Number.isFinite(exp)) throw new Error()
    return exp * 1000
  } catch {
    throw new ApiError(
      'Unable to read this session. Please sign in again.',
      401,
    )
  }
}
export function AuthProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<Session | null>(null)
  const [notice, setNotice] = useState('')
  const logout = useCallback((message = '') => {
    setSession(null)
    setNotice(message)
  }, [])
  const login = useCallback(async (email: string, password: string) => {
    const result = await apiRequest<{
      access_token: string
      token_type: 'bearer'
    }>('/auth/login', { method: 'POST', body: { email, password } })
    // Unverified decoding is only an expiry UX hint. Server validation remains authoritative.
    const expiresAt = tokenExpiration(result.access_token)
    if (expiresAt <= Date.now())
      throw new ApiError('Your session has expired. Please sign in again.', 401)
    const user = await apiRequest<Identity>('/auth/me', {
      token: result.access_token,
    })
    setNotice('')
    setSession({ token: result.access_token, user, expiresAt })
  }, [])
  useEffect(() => {
    if (!session) return
    const expire = () => {
      if (Date.now() >= session.expiresAt)
        logout('Your session has expired. Please sign in again.')
    }
    const timer = window.setTimeout(
      expire,
      Math.min(session.expiresAt - Date.now(), 2147483647),
    )
    window.addEventListener('focus', expire)
    return () => {
      window.clearTimeout(timer)
      window.removeEventListener('focus', expire)
    }
  }, [session, logout])
  return (
    <AuthContext.Provider value={{ session, notice, login, logout }}>
      {children}
    </AuthContext.Provider>
  )
}
export function useAuth() {
  const value = useContext(AuthContext)
  if (!value) throw new Error('Authentication provider is required')
  return value
}
export function useApi() {
  const { session, logout } = useAuth()
  return useCallback(
    async <T,>(
      path: string,
      options: Omit<RequestOptions, 'token'> = {},
    ): Promise<T> => {
      if (!session || session.expiresAt <= Date.now()) {
        logout('Your session has expired. Please sign in again.')
        throw new ApiError('Please sign in again.', 401)
      }
      try {
        return await apiRequest<T>(path, { ...options, token: session.token })
      } catch (error) {
        if (error instanceof ApiError && error.status === 401)
          logout('Your session has expired. Please sign in again.')
        throw error
      }
    },
    [session, logout],
  )
}
