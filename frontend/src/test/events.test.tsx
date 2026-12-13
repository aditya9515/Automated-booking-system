import { act, fireEvent, screen, waitFor } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { exampleEvent, signIn } from './helpers'
describe('Event discovery', () => {
  it('shows loading then real event fields, INR price and availability', async () => {
    let resolve!: (value: unknown) => void
    await signIn(
      'customer',
      () =>
        new Promise((result) => {
          resolve = result
        }),
    )
    expect(await screen.findByRole('status')).toHaveTextContent(/loading/i)
    await act(async () => resolve([exampleEvent]))
    expect(
      await screen.findByRole('heading', { name: exampleEvent.name }),
    ).toBeInTheDocument()
    expect(screen.getByText(exampleEvent.venue)).toBeInTheDocument()
    expect(
      screen.getByText('₹1,250.50', { selector: '.card-price strong' }),
    ).toBeInTheDocument()
    expect(screen.getByText(/24 seats available/)).toBeInTheDocument()
  })
  it('sends all supported filters using backend parameter names and zoned dates', async () => {
    const fetched = await signIn('customer', () => [exampleEvent])
    await screen.findByRole('heading', { name: exampleEvent.name })
    const values = {
      'Event name': 'Midnight',
      Venue: 'Courtyard',
      Category: 'concert',
      'From date and time': '2099-02-01T09:00',
      'To date and time': '2099-03-01T20:00',
      'Minimum price': '100',
      'Maximum price': '1500',
    }
    for (const [name, value] of Object.entries(values))
      fireEvent.change(screen.getByLabelText(name), { target: { value } })
    fireEvent.click(screen.getByRole('button', { name: 'Search events' }))
    await waitFor(() =>
      expect(
        fetched.mock.calls.some(([url]) =>
          String(url).includes('/events/search?'),
        ),
      ).toBe(true),
    )
    const request = fetched.mock.calls.findLast(([url]) =>
      String(url).includes('/events/search?'),
    )!
    const query = new URL(String(request[0]), 'http://localhost').searchParams
    expect(Object.fromEntries(query)).toEqual({
      name: 'Midnight',
      venue: 'Courtyard',
      category: 'concert',
      date_from: new Date(values['From date and time']).toISOString(),
      date_to: new Date(values['To date and time']).toISOString(),
      min_price: '100',
      max_price: '1500',
    })
  })
  it.each(['empty', 'error'])('handles %s results', async (state) => {
    await signIn('customer', () =>
      state === 'empty'
        ? []
        : Response.json(
            { detail: 'Unable to retrieve events.' },
            { status: 500 },
          ),
    )
    if (state === 'empty')
      expect(
        await screen.findByRole('heading', { name: 'No events found.' }),
      ).toBeInTheDocument()
    else
      expect(await screen.findByRole('alert')).toHaveTextContent(
        'Unable to retrieve events.',
      )
  })
  it('clears authentication on server-side session rejection', async () => {
    await signIn('customer', () =>
      Response.json(
        { detail: 'Invalid authentication credentials.' },
        { status: 401 },
      ),
    )
    expect(
      await screen.findByRole('heading', { name: 'Welcome back.' }),
    ).toBeInTheDocument()
    expect(await screen.findByRole('alert')).toHaveTextContent(/expired/i)
  })
})
