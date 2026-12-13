import { fireEvent, screen, waitFor, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { exampleEvent, signIn } from './helpers'
async function admin(handler: (path: string, init: RequestInit) => unknown) {
  const fetched = await signIn('admin', handler)
  fireEvent.click(screen.getByRole('link', { name: 'Manage events' }))
  await screen.findByRole('heading', { name: 'Make something happen.' })
  return fetched
}
function fill(form: HTMLElement) {
  const values = {
    'Event code': 'NEW-EVENT',
    'Event name': 'A new experience',
    Venue: 'City Hall',
    Category: 'theatre',
    'Starts at': '2099-05-01T18:30',
    'Ticket price (INR)': '950.50',
    'Available seats': '100',
  }
  for (const [label, value] of Object.entries(values))
    fireEvent.change(within(form).getByLabelText(label), { target: { value } })
}
describe('Administrator event management', () => {
  it('creates events using exact backend fields and timezone-aware timestamps', async () => {
    const fetched = await admin((_path, init) =>
      init.method === 'POST'
        ? { ...exampleEvent, name: 'A new experience' }
        : [exampleEvent],
    )
    fireEvent.click(screen.getByRole('button', { name: 'Create event' }))
    const form = screen.getByRole('form', { name: 'Create event' })
    fill(form)
    fireEvent.click(within(form).getByRole('button', { name: 'Save event' }))
    expect(await screen.findByRole('status')).toHaveTextContent(
      /event created/i,
    )
    const call = fetched.mock.calls.find(
      ([url, init]) =>
        String(url).endsWith('/api/events') && init?.method === 'POST',
    )!
    expect(JSON.parse(String(call[1]?.body))).toEqual({
      event_code: 'NEW-EVENT',
      name: 'A new experience',
      venue: 'City Hall',
      category: 'theatre',
      starts_at: new Date('2099-05-01T18:30').toISOString(),
      ticket_price: '950.50',
      seats_available: 100,
    })
  })
  it('updates metadata without sending availability', async () => {
    const fetched = await admin((_path, init) =>
      init.method === 'PUT' ? exampleEvent : [exampleEvent],
    )
    fireEvent.click(await screen.findByRole('button', { name: 'Edit event' }))
    const form = screen.getByRole('form', { name: 'Edit event' })
    expect(
      within(form).queryByLabelText('Available seats'),
    ).not.toBeInTheDocument()
    fireEvent.change(within(form).getByLabelText('Event name'), {
      target: { value: 'Changed name' },
    })
    fireEvent.click(within(form).getByRole('button', { name: 'Save event' }))
    await screen.findByRole('status')
    const call = fetched.mock.calls.find(([, init]) => init?.method === 'PUT')!
    expect(JSON.parse(String(call[1]?.body))).not.toHaveProperty(
      'seats_available',
    )
    expect(JSON.parse(String(call[1]?.body)).name).toBe('Changed name')
  })
  it('confirms deletion and accepts the backend 204 response', async () => {
    let deleted = false
    const fetched = await admin((_path, init) => {
      if (init.method === 'DELETE') {
        deleted = true
        return new Response(null, { status: 204 })
      }
      return deleted ? [] : [exampleEvent]
    })
    fireEvent.click(await screen.findByRole('button', { name: 'Delete event' }))
    expect(
      fetched.mock.calls.some(([, init]) => init?.method === 'DELETE'),
    ).toBe(false)
    fireEvent.click(screen.getByRole('button', { name: 'Confirm deletion' }))
    expect(await screen.findByRole('status')).toHaveTextContent(
      /event deleted/i,
    )
    await waitFor(() =>
      expect(
        screen.queryByRole('heading', { name: exampleEvent.name }),
      ).not.toBeInTheDocument(),
    )
  })
  it('adds strict integer seats through the dedicated endpoint', async () => {
    const fetched = await admin((path) =>
      path.endsWith('/add-seats')
        ? { ...exampleEvent, seats_available: 29 }
        : [exampleEvent],
    )
    fireEvent.click(await screen.findByRole('button', { name: 'Add seats' }))
    const field = screen.getByLabelText('Seats to add')
    fireEvent.change(field, { target: { value: '1.5' } })
    expect(
      screen.getByRole('button', { name: 'Confirm seat addition' }),
    ).toBeDisabled()
    fireEvent.change(field, { target: { value: '5' } })
    fireEvent.click(
      screen.getByRole('button', { name: 'Confirm seat addition' }),
    )
    expect(await screen.findByRole('status')).toHaveTextContent(/seats added/i)
    const call = fetched.mock.calls.find(([url]) =>
      String(url).endsWith('/events/101/add-seats'),
    )!
    expect(JSON.parse(String(call[1]?.body))).toEqual({ seats: 5 })
  })
  it.each([409, 403])(
    'surfaces backend %s conflicts without pretending the mutation succeeded',
    async (status) => {
      await admin((_path, init) =>
        init.method === 'DELETE'
          ? Response.json(
              {
                detail:
                  status === 409
                    ? 'Events with booking history cannot be deleted.'
                    : 'Administrator access required.',
              },
              { status },
            )
          : [exampleEvent],
      )
      fireEvent.click(
        await screen.findByRole('button', { name: 'Delete event' }),
      )
      fireEvent.click(screen.getByRole('button', { name: 'Confirm deletion' }))
      expect(await screen.findByRole('alert')).toHaveTextContent(
        status === 409 ? /booking history/ : /Administrator access/,
      )
      expect(
        screen.getByRole('heading', { name: exampleEvent.name }),
      ).toBeInTheDocument()
    },
  )
})
