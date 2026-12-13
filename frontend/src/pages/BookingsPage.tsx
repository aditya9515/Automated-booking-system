import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { useApi } from '../auth'
import { ApiError, errorMessage } from '../api'
import { eventDate, money } from '../format'
import type { BookingHistory, BookingRecord } from '../types'
import { EmptyState, Loading, Notice } from '../components/ui'
function BookingItem({
  booking,
  busy,
  cancel,
}: {
  booking: BookingHistory
  busy: boolean
  cancel: () => void
}) {
  const [now, setNow] = useState(Date.now)
  useEffect(() => {
    const remaining = new Date(booking.event.starts_at).getTime() - Date.now()
    if (remaining <= 0) return
    const timer = window.setTimeout(
      () => setNow(Date.now()),
      Math.min(remaining, 2147483647),
    )
    return () => window.clearTimeout(timer)
  }, [booking.event.starts_at, now])
  const started = new Date(booking.event.starts_at).getTime() <= now
  const cancelled = booking.status === 'cancelled'
  return (
    <article className={`booking-card ${cancelled ? 'is-cancelled' : ''}`}>
      <div className="booking-card-main">
        <div className="booking-topline">
          <span className="category-label">{booking.event.category}</span>
          <span className={`status-badge ${cancelled ? 'cancelled' : ''}`}>
            {cancelled ? 'Cancelled' : 'Confirmed'}
          </span>
        </div>
        <h2>{booking.event.name}</h2>
        <p className="event-location">
          ⌖ <span>{booking.event.venue}</span>
        </p>
        <p className="event-date">
          ◷{' '}
          <time dateTime={booking.event.starts_at}>
            {eventDate(booking.event.starts_at)}
          </time>
        </p>
        <div className="booking-details">
          <span>
            {booking.ticket_count}{' '}
            {booking.ticket_count === 1 ? 'ticket' : 'tickets'}
          </span>
          <span>Booking #{booking.id}</span>
          <span>Booked {eventDate(booking.booked_at)}</span>
        </div>
      </div>
      <div className="booking-card-action">
        <small>PURCHASE TOTAL</small>
        <strong>{money(booking.total_price)}</strong>
        <span className="form-hint">Price preserved at booking</span>
        <button
          className={`button ${cancelled || started ? 'secondary' : 'danger'}`}
          disabled={busy || cancelled || started}
          onClick={cancel}
        >
          {cancelled
            ? 'Already cancelled'
            : started
              ? 'Event started'
              : busy
                ? 'Cancelling…'
                : 'Cancel booking'}
        </button>
      </div>
    </article>
  )
}
export default function BookingsPage() {
  const api = useApi()
  const [bookings, setBookings] = useState<BookingHistory[]>([])
  const [busy, setBusy] = useState(true)
  const [version, setVersion] = useState(0)
  const [error, setError] = useState('')
  const [feedback, setFeedback] = useState('')
  const [cancelling, setCancelling] = useState<number | null>(null)
  useEffect(() => {
    const controller = new AbortController()
    setBusy(true)
    api<BookingHistory[]>('/bookings/me', { signal: controller.signal })
      .then((result) => {
        if (!controller.signal.aborted) setBookings(result)
      })
      .catch((failure) => {
        if (!controller.signal.aborted) setError(errorMessage(failure))
      })
      .finally(() => {
        if (!controller.signal.aborted) setBusy(false)
      })
    return () => controller.abort()
  }, [api, version])
  async function cancel(id: number) {
    setCancelling(id)
    setError('')
    setFeedback('')
    try {
      await api<BookingRecord>(`/bookings/${id}/cancel`, { method: 'POST' })
      setFeedback(
        'Booking cancelled. Your tickets have been returned to availability.',
      )
    } catch (failure) {
      setError(
        errorMessage(failure) +
          (failure instanceof ApiError && failure.status === 0
            ? ' Refresh your bookings before trying again.'
            : ''),
      )
    } finally {
      setCancelling(null)
      setVersion((value) => value + 1)
    }
  }
  return (
    <main id="main-content" className="container">
      <div className="page-intro">
        <div>
          <span className="eyebrow">YOUR TICKETS TO GOOD TIMES</span>
          <h1>Your plans, all in one place.</h1>
          <p className="muted">
            Keep track of what's next, and the memories you've already made.
          </p>
        </div>
        <Link to="/events" className="button secondary">
          Find more events ↗
        </Link>
      </div>
      <div className="booking-summary">
        <span>
          <strong>
            {bookings.filter((item) => item.status === 'confirmed').length}
          </strong>{' '}
          confirmed bookings
        </span>
        <span>
          <strong>
            {bookings.filter((item) => item.status === 'cancelled').length}
          </strong>{' '}
          cancelled bookings
        </span>
        <p>Cancellation is available before your event starts.</p>
      </div>
      {feedback && <Notice kind="success">{feedback}</Notice>}
      {error && <Notice>{error}</Notice>}
      {busy ? (
        <Loading label="Loading your bookings…" />
      ) : bookings.length === 0 ? (
        <EmptyState title="Your next plan is waiting.">
          You haven't booked an event yet. Discover something you'll love and
          save your spot.
        </EmptyState>
      ) : (
        <div className="bookings-list">
          {bookings.map((booking) => (
            <BookingItem
              key={booking.id}
              booking={booking}
              busy={cancelling === booking.id}
              cancel={() => void cancel(booking.id)}
            />
          ))}
        </div>
      )}
    </main>
  )
}
