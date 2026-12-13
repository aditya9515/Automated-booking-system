import { useState } from 'react'
import type { FormEvent } from 'react'
import { useApi } from '../auth'
import { errorMessage } from '../api'
import { localDateTime } from '../format'
import type { EventRecord } from '../types'
import { Notice } from './ui'
export default function EventEditor({
  event,
  onSaved,
  onClose,
}: {
  event?: EventRecord
  onSaved: (event: EventRecord) => void
  onClose: () => void
}) {
  const api = useApi()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  async function submit(submission: FormEvent<HTMLFormElement>) {
    submission.preventDefault()
    setBusy(true)
    setError('')
    const data = new FormData(submission.currentTarget)
    const suppliedStart = String(data.get('starts_at'))
    const unchangedStart =
      event &&
      new Date(suppliedStart).getTime() ===
        new Date(localDateTime(event.starts_at)).getTime()
    const body: Record<string, string | number> = {
      event_code: String(data.get('event_code')),
      name: String(data.get('name')),
      venue: String(data.get('venue')),
      category: String(data.get('category')),
      starts_at: unchangedStart
        ? event.starts_at
        : new Date(suppliedStart).toISOString(),
      ticket_price: String(data.get('ticket_price')),
    }
    if (!event) body.seats_available = Number(data.get('seats_available'))
    try {
      onSaved(
        await api<EventRecord>(event ? `/events/${event.id}` : '/events', {
          method: event ? 'PUT' : 'POST',
          body,
        }),
      )
    } catch (failure) {
      setError(errorMessage(failure))
    } finally {
      setBusy(false)
    }
  }
  return (
    <section className="editor-panel">
      <div className="section-heading">
        <div>
          <span className="eyebrow">EVENT DETAILS</span>
          <h2>
            {event ? 'Edit your event' : 'Create something worth attending'}
          </h2>
        </div>
        <button type="button" className="button quiet" onClick={onClose}>
          Close editor
        </button>
      </div>
      {error && <Notice>{error}</Notice>}
      <form
        aria-label={event ? 'Edit event' : 'Create event'}
        onSubmit={submit}
      >
        <fieldset disabled={busy} className="editor-fields">
          <label>
            Event code
            <input
              name="event_code"
              required
              defaultValue={event?.event_code}
              placeholder="GATHER-2026-01"
            />
          </label>
          <label>
            Event name
            <input
              name="name"
              required
              defaultValue={event?.name}
              placeholder="Give your event a great name"
            />
          </label>
          <label>
            Venue
            <input
              name="venue"
              required
              defaultValue={event?.venue}
              placeholder="Venue and city"
            />
          </label>
          <label>
            Category
            <input
              name="category"
              required
              defaultValue={event?.category}
              placeholder="e.g. concert, theatre, conference"
            />
          </label>
          <label>
            Starts at
            <input
              aria-label="Starts at"
              aria-describedby="start-time-help"
              type="datetime-local"
              name="starts_at"
              required
              defaultValue={event ? localDateTime(event.starts_at) : undefined}
            />
            <span id="start-time-help" className="form-hint">
              Your local timezone; sent with an explicit UTC offset.
            </span>
          </label>
          <label>
            Ticket price (INR)
            <input
              type="number"
              name="ticket_price"
              required
              min="0"
              max="9999999999.99"
              step=".01"
              defaultValue={event?.ticket_price}
              placeholder="0.00"
            />
          </label>
          {!event && (
            <label>
              Available seats
              <input
                type="number"
                name="seats_available"
                required
                min="0"
                max="2147483647"
                step="1"
                defaultValue="0"
              />
            </label>
          )}
        </fieldset>
        {event && (
          <p className="form-hint">
            Use Add seats to increase availability. Events with booking history
            cannot be rescheduled.
          </p>
        )}
        <div className="editor-actions">
          <button className="button primary" disabled={busy}>
            {busy ? 'Saving…' : 'Save event'}
          </button>
          <button
            type="button"
            className="button secondary"
            onClick={onClose}
            disabled={busy}
          >
            Cancel editing
          </button>
        </div>
      </form>
    </section>
  )
}
