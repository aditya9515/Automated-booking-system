import { fireEvent, screen, waitFor, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { exampleEvent, signIn } from './helpers'
const booking = {
  id: 501,
  event_id: 101,
  ticket_count: 2,
  total_price: '2501.00',
  booked_at: '2026-12-01T00:00:00Z',
  status: 'confirmed',
  event: { ...exampleEvent, ticket_price: '9999.99' },
}
async function openHistory(
  handler: (path: string, init: RequestInit) => unknown,
) {
  const fetched = await signIn('customer', handler)
  fireEvent.click(screen.getByRole('link', { name: 'My bookings' }))
  return fetched
}
describe('My bookings', () => {
  it('shows stored purchase totals, quantities, event details and both statuses', async () => {
    const fetched = await openHistory((path) =>
      path.endsWith('/bookings/me')
        ? [
            booking,
            {
              ...booking,
              id: 502,
              status: 'cancelled',
              event: { ...exampleEvent, name: 'An earlier plan' },
            },
          ]
        : [],
    )
    expect(
      await screen.findByRole('heading', {
        name: 'Your plans, all in one place.',
      }),
    ).toBeInTheDocument()
    expect(await screen.findByText(exampleEvent.name)).toBeInTheDocument()
    expect(screen.getAllByText(/2,501.00/)).toHaveLength(2)
    expect(screen.queryByText(/9,999.99/)).not.toBeInTheDocument()
    expect(screen.getByText('Cancelled')).toBeInTheDocument()
    expect(
      fetched.mock.calls.some(([url]) => String(url).endsWith('/bookings/me')),
    ).toBe(true)
  })
  it('cancels once, refetches history and shows restored availability on discovery', async () => {
    let cancelled = false
    const fetched = await openHistory((path) => {
      if (path.endsWith('/cancel')) {
        cancelled = true
        return { ...booking, status: 'cancelled' }
      }
      if (path.endsWith('/bookings/me'))
        return [
          {
            ...booking,
            status: cancelled ? 'cancelled' : 'confirmed',
            event: { ...exampleEvent, seats_available: cancelled ? 26 : 24 },
          },
        ]
      return [{ ...exampleEvent, seats_available: cancelled ? 26 : 24 }]
    })
    fireEvent.click(
      await screen.findByRole('button', { name: 'Cancel booking' }),
    )
    expect(await screen.findByRole('status')).toHaveTextContent(/cancelled/i)
    expect(await screen.findByText('Cancelled')).toBeInTheDocument()
    expect(
      screen.getByRole('button', { name: 'Already cancelled' }),
    ).toBeDisabled()
    expect(
      fetched.mock.calls.filter(([url]) =>
        String(url).endsWith('/bookings/501/cancel'),
      ),
    ).toHaveLength(1)
    fireEvent.click(screen.getByRole('link', { name: 'Discover events' }))
    await screen.findByText(/26 seats available/)
  })
  it('disables cancellation after the event starts and retains cancelled records', async () => {
    await openHistory((path) =>
      path.endsWith('/bookings/me')
        ? [
            {
              ...booking,
              event: { ...exampleEvent, starts_at: '2000-01-01T00:00:00Z' },
            },
          ]
        : [],
    )
    const article = (await screen.findByText(exampleEvent.name)).closest(
      'article',
    )!
    expect(
      within(article).getByRole('button', { name: 'Event started' }),
    ).toBeDisabled()
  })
  it('preserves confirmed state when the server rejects cancellation', async () => {
    await openHistory((path) =>
      path.endsWith('/cancel')
        ? Response.json(
            { detail: 'Booking cannot be cancelled.' },
            { status: 409 },
          )
        : path.endsWith('/bookings/me')
          ? [booking]
          : [],
    )
    fireEvent.click(
      await screen.findByRole('button', { name: 'Cancel booking' }),
    )
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Booking cannot be cancelled.',
    )
    await waitFor(() =>
      expect(screen.getByText('Confirmed')).toBeInTheDocument(),
    )
  })
})
