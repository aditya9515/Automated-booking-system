import { fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter, useNavigate } from 'react-router-dom'
import { expect, it } from 'vitest'
import App from '../App'
import { AuthProvider } from '../auth'
import { exampleEvent, mockApi, token } from './helpers'
function NavigationDriver() {
  const navigate = useNavigate()
  return (
    <>
      <button onClick={() => navigate('/')}>Open homepage</button>
      <button onClick={() => navigate('/admin')}>Open admin directly</button>
    </>
  )
}
async function signedInCustomer() {
  mockApi((path) =>
    path.endsWith('/auth/login')
      ? { access_token: token(), token_type: 'bearer' }
      : path.endsWith('/auth/me')
        ? { id: 7, role: 'customer' }
        : [exampleEvent],
  )
  render(
    <MemoryRouter initialEntries={['/login']}>
      <AuthProvider>
        <NavigationDriver />
        <App />
      </AuthProvider>
    </MemoryRouter>,
  )
  fireEvent.change(screen.getByLabelText('Email address'), {
    target: { value: 'synthetic@example.com' },
  })
  fireEvent.change(screen.getByLabelText('Password'), {
    target: { value: 'Synthetic-password!' },
  })
  fireEvent.click(screen.getByRole('button', { name: 'Sign in' }))
  await screen.findByRole('button', { name: 'Log out' })
}
it('opens the actual event dashboard from the authenticated homepage', async () => {
  await signedInCustomer()
  fireEvent.click(screen.getByRole('button', { name: 'Open homepage' }))
  expect(await screen.findByLabelText('Event name')).toBeInTheDocument()
  expect(
    await screen.findByRole('heading', { name: exampleEvent.name }),
  ).toBeInTheDocument()
})
it('denies direct administrator navigation for an authenticated customer', async () => {
  await signedInCustomer()
  fireEvent.click(screen.getByRole('button', { name: 'Open admin directly' }))
  expect(await screen.findByRole('alert')).toHaveTextContent(
    'Administrator access required.',
  )
  expect(
    screen.queryByRole('button', { name: 'Create event' }),
  ).not.toBeInTheDocument()
})
