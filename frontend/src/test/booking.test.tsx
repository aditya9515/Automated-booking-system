import { fireEvent, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { exampleEvent, signIn } from './helpers'
describe('Ticket booking', () => {
  it('calculates exact decimal totals, sends only quantity and refreshes availability', async () => {
    let booked = false
    const fetched = await signIn('customer', (path) => {
      if (path.endsWith('/book')) {
        booked = true
        return {
          id: 501,
          event_id: 101,
          ticket_count: 2,
          total_price: '2501.00',
          booked_at: '2099-01-01T00:00:00Z',
          status: 'confirmed',
        }
      }
      return [{ ...exampleEvent, seats_available: booked ? 22 : 24 }]
    })
    fireEvent.change(
      await screen.findByLabelText(`Tickets for ${exampleEvent.name}`),
      { target: { value: '2' } },
    )
    expect(screen.getByText(/Total.*2,501.00/)).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Book tickets' }))
    expect(await screen.findByRole('status')).toHaveTextContent(
      /booking confirmed/i,
    )
    await screen.findByText(/22 seats available/)
    const request = fetched.mock.calls.find(([url]) =>
      String(url).endsWith('/events/101/book'),
    )!
    expect(JSON.parse(String(request[1]?.body))).toEqual({ tickets: 2 })
  })
  it.each([0, 1.5, 25])('prevents invalid quantity %s', async (quantity) => {
    const fetched = await signIn('customer', () => [exampleEvent])
    fireEvent.change(
      await screen.findByLabelText(`Tickets for ${exampleEvent.name}`),
      { target: { value: String(quantity) } },
    )
    expect(screen.getByRole('button', { name: 'Book tickets' })).toBeDisabled()
    expect(
      fetched.mock.calls.some(([url]) => String(url).endsWith('/book')),
    ).toBe(false)
  })
  it.each(['sold-out', 'started'])('disables %s events', async (state) => {
    await signIn('customer', () => [
      {
        ...exampleEvent,
        seats_available: state === 'sold-out' ? 0 : 5,
        starts_at:
          state === 'started' ? '2000-01-01T00:00:00Z' : exampleEvent.starts_at,
      },
    ])
    expect(
      await screen.findByRole('button', {
        name: state === 'sold-out' ? 'Sold out' : 'Event started',
      }),
    ).toBeDisabled()
  })
  it('shows authoritative conflicts and refreshes stale availability without retrying the mutation', async () => {
    let failed = false
    const fetched = await signIn('customer', (path) => {
      if (path.endsWith('/book')) {
        failed = true
        return Response.json(
          { detail: 'Event has started or insufficient seats are available.' },
          { status: 409 },
        )
      }
      return [{ ...exampleEvent, seats_available: failed ? 0 : 24 }]
    })
    fireEvent.click(await screen.findByRole('button', { name: 'Book tickets' }))
    expect(await screen.findByRole('alert')).toHaveTextContent(
      /insufficient seats/,
    )
    expect(
      await screen.findByRole('button', { name: 'Sold out' }),
    ).toBeDisabled()
    expect(
      fetched.mock.calls.filter(([url]) => String(url).endsWith('/book')),
    ).toHaveLength(1)
  })
  it('uses integer paise arithmetic for displayed purchase totals', async () => {
    const { purchaseTotal } = await import('../format')
    expect(purchaseTotal('0.10', 3)).toBe('0.30')
    expect(purchaseTotal('9999999999.99', 2147483647)).toBe(
      '21474836469978525163.53',
    )
  })
})
