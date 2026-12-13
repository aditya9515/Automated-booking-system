import { render, screen, fireEvent } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { vi } from 'vitest'
export const exampleEvent = {
  id: 101,
  event_code: 'GATHER-01',
  name: 'The Midnight Sessions',
  venue: 'The Courtyard, Bengaluru',
  category: 'concert',
  starts_at: '2099-02-20T13:30:00Z',
  ticket_price: '1250.50',
  seats_available: 24,
}
export const token = (seconds = 1800) =>
  `e30.${btoa(JSON.stringify({ sub: '7', exp: Math.floor(Date.now() / 1000) + seconds }))}.synthetic`
export function mockApi(
  handler: (path: string, init: RequestInit) => unknown | Promise<unknown>,
) {
  const mocked = vi.fn(
    async (url: string | URL | Request, init: RequestInit = {}) => {
      const body = await handler(String(url), init)
      return body instanceof Response ? body : Response.json(body)
    },
  )
  vi.stubGlobal('fetch', mocked)
  return mocked
}
export async function renderApp(path = '/login') {
  const { default: App } = await import('../App')
  const { AuthProvider } = await import('../auth')
  return render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider>
        <App />
      </AuthProvider>
    </MemoryRouter>,
  )
}
export async function signIn(
  role: 'customer' | 'admin' = 'customer',
  handler?: (path: string, init: RequestInit) => unknown | Promise<unknown>,
) {
  const fetched = mockApi((path, init) => {
    if (path.endsWith('/auth/login'))
      return { access_token: token(), token_type: 'bearer' }
    if (path.endsWith('/auth/me')) return { id: 7, role }
    if (handler) return handler(path, init)
    if (path.includes('/events')) return []
    return []
  })
  await renderApp()
  fireEvent.change(screen.getByLabelText('Email address'), {
    target: { value: 'customer@example.com' },
  })
  fireEvent.change(screen.getByLabelText('Password'), {
    target: { value: 'Synthetic-password!' },
  })
  fireEvent.click(screen.getByRole('button', { name: 'Sign in' }))
  await screen.findByRole('button', { name: 'Log out' })
  return fetched
}
