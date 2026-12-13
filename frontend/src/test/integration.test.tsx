import { act, fireEvent, screen, within } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import { exampleEvent, signIn } from './helpers'
describe('Integration boundaries', () => {
  it('preserves the original precise timestamp when editing other metadata', async () => {
    const precise = {
      ...exampleEvent,
      starts_at: '2099-02-20T13:30:45.123456Z',
    }
    const fetched = await signIn('admin', (_path, init) =>
      init.method === 'PUT' ? precise : [precise],
    )
    fireEvent.click(screen.getByRole('link', { name: 'Manage events' }))
    fireEvent.click(await screen.findByRole('button', { name: 'Edit event' }))
    const form = screen.getByRole('form', { name: 'Edit event' })
    fireEvent.change(within(form).getByLabelText('Event name'), {
      target: { value: 'A clearer title' },
    })
    fireEvent.click(within(form).getByRole('button', { name: 'Save event' }))
    await screen.findByRole('status')
    const request = fetched.mock.calls.find(
      ([, init]) => init?.method === 'PUT',
    )!
    expect(JSON.parse(String(request[1]?.body)).starts_at).toBe(
      precise.starts_at,
    )
  })
  it('expires an active session when a background tab resumes', async () => {
    await signIn()
    vi.useFakeTimers({ toFake: ['Date'] })
    vi.setSystemTime(Date.now() + 31 * 60 * 1000)
    await act(async () => window.dispatchEvent(new Event('focus')))
    expect(
      screen.getByRole('heading', { name: 'Welcome back.' }),
    ).toBeInTheDocument()
    expect(screen.getByRole('alert')).toHaveTextContent(/expired/i)
  })
})
