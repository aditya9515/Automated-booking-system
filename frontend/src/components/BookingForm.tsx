import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { useApi } from '../auth'
import { ApiError, errorMessage } from '../api'
import { money, purchaseTotal } from '../format'
import type { BookingRecord, EventRecord } from '../types'
export default function BookingForm({
  event,
  onResult,
}: {
  event: EventRecord
  onResult: (text: string, success: boolean) => void
}) {
  const api = useApi()
  const [quantity, setQuantity] = useState('1')
  const [busy, setBusy] = useState(false)
  const [now, setNow] = useState(Date.now)
  useEffect(() => {
    const remaining = new Date(event.starts_at).getTime() - Date.now()
    if (remaining <= 0) return
    const timer = window.setTimeout(
      () => setNow(Date.now()),
      Math.min(remaining, 2147483647),
    )
    return () => window.clearTimeout(timer)
  }, [event.starts_at, now])
  const tickets = Number(quantity)
  const valid =
    quantity.trim() !== '' &&
    Number.isInteger(tickets) &&
    tickets > 0 &&
    tickets <= Math.min(event.seats_available, 2147483647)
  const started = new Date(event.starts_at).getTime() <= now
  async function submit(submission: FormEvent) {
    submission.preventDefault()
    if (!valid || started || busy) return
    setBusy(true)
    try {
      const result = await api<BookingRecord>(`/events/${event.id}/book`, {
        method: 'POST',
        body: { tickets },
      })
      onResult(
        `Booking confirmed! ${result.ticket_count} ticket${result.ticket_count === 1 ? '' : 's'} · ${money(result.total_price)}. Find your tickets in My bookings.`,
        true,
      )
    } catch (error) {
      onResult(
        errorMessage(error) +
          (error instanceof ApiError && error.status === 0
            ? ' Check My bookings before trying again.'
            : ''),
        false,
      )
    } finally {
      setBusy(false)
    }
  }
  return (
    <form className="booking-form" onSubmit={submit}>
      <div className="quantity-row">
        <label>
          Tickets
          <input
            aria-label={`Tickets for ${event.name}`}
            type="number"
            min="1"
            max={event.seats_available}
            step="1"
            value={quantity}
            onChange={(change) => setQuantity(change.target.value)}
            disabled={busy || event.seats_available === 0 || started}
          />
        </label>
        <span className="purchase-total">
          {valid
            ? `Total ${money(purchaseTotal(event.ticket_price, tickets))}`
            : 'Choose a valid quantity'}
        </span>
      </div>
      <button
        className="button primary full"
        disabled={!valid || started || busy}
      >
        {started
          ? 'Event started'
          : event.seats_available === 0
            ? 'Sold out'
            : busy
              ? 'Booking…'
              : 'Book tickets'}
      </button>
      <p className="form-hint">
        Purchase totals are confirmed by the server.{' '}
        <Link to="/bookings">My bookings ↗</Link>
      </p>
    </form>
  )
}
