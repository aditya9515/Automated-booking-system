import { fireEvent, screen, waitFor } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { mockApi, renderApp, signIn, token } from './helpers'
describe('Authentication journeys', () => {
  it('redirects protected pages to sign in', async () => {
    await renderApp('/bookings')
    expect(
      await screen.findByRole('heading', { name: 'Welcome back.' }),
    ).toBeInTheDocument()
  })
  it('logs in with the exact supplied password, loads database identity and logs out', async () => {
    const requests: RequestInit[] = []
    mockApi((path, init) => {
      if (path.endsWith('/login')) {
        requests.push(init)
        return { access_token: token(), token_type: 'bearer' }
      }
      if (path.endsWith('/me')) return { id: 7, role: 'customer' }
      return []
    })
    await renderApp()
    fireEvent.change(screen.getByLabelText('Email address'), {
      target: { value: 'customer@example.com' },
    })
    fireEvent.change(screen.getByLabelText('Password'), {
      target: { value: '  Synthetic-password!  ' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Sign in' }))
    await screen.findByRole('button', { name: 'Log out' })
    expect(JSON.parse(String(requests[0].body)).password).toBe(
      '  Synthetic-password!  ',
    )
    expect(localStorage.length).toBe(0)
    expect(sessionStorage.length).toBe(0)
    expect(
      screen.queryByRole('link', { name: 'Manage events' }),
    ).not.toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Log out' }))
    expect(
      await screen.findByRole('heading', { name: 'Welcome back.' }),
    ).toBeInTheDocument()
  })
  it('registers customers without a role field then directs them to sign in', async () => {
    const mocked = mockApi(() => ({
      id: 7,
      email: 'new@example.com',
      role: 'customer',
    }))
    await renderApp('/register')
    fireEvent.change(screen.getByLabelText('Email address'), {
      target: { value: 'new@example.com' },
    })
    fireEvent.change(screen.getByLabelText('Password'), {
      target: { value: 'Synthetic-password!' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Create account' }))
    await screen.findByRole('heading', { name: 'Welcome back.' })
    expect(JSON.parse(String(mocked.mock.calls[0][1]?.body))).toEqual({
      email: 'new@example.com',
      password: 'Synthetic-password!',
    })
  })
  it('shows generic invalid credential feedback without authenticating', async () => {
    mockApi(() =>
      Response.json({ detail: 'Invalid email or password.' }, { status: 401 }),
    )
    await renderApp()
    fireEvent.change(screen.getByLabelText('Email address'), {
      target: { value: 'test@example.com' },
    })
    fireEvent.change(screen.getByLabelText('Password'), {
      target: { value: 'wrong' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Sign in' }))
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Invalid email or password.',
    )
  })
  it('rejects expired tokens before establishing a session', async () => {
    mockApi((path) =>
      path.endsWith('/login')
        ? { access_token: token(-1), token_type: 'bearer' }
        : { id: 7, role: 'customer' },
    )
    await renderApp()
    fireEvent.change(screen.getByLabelText('Email address'), {
      target: { value: 'test@example.com' },
    })
    fireEvent.change(screen.getByLabelText('Password'), {
      target: { value: 'Synthetic-password!' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Sign in' }))
    expect(await screen.findByRole('alert')).toHaveTextContent(/expired/i)
    expect(
      screen.queryByRole('button', { name: 'Log out' }),
    ).not.toBeInTheDocument()
  })
  it('shows administrator navigation only after database identity is loaded', async () => {
    await signIn('admin')
    await waitFor(() =>
      expect(
        screen.getByRole('link', { name: 'Manage events' }),
      ).toBeInTheDocument(),
    )
  })
})
