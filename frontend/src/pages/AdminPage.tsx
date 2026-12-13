import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { useApi, useAuth } from '../auth'
import { errorMessage } from '../api'
import { eventDate, money } from '../format'
import type { EventRecord } from '../types'
import EventEditor from '../components/EventEditor'
import { EmptyState, Loading, Notice } from '../components/ui'
function SeatAdder({
  event,
  onSaved,
  onClose,
}: {
  event: EventRecord
  onSaved: (event: EventRecord) => void
  onClose: () => void
}) {
  const api = useApi()
  const [value, setValue] = useState('1')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const seats = Number(value)
  const valid = Number.isInteger(seats) && seats > 0 && seats <= 2147483647
  async function submit(submission: FormEvent) {
    submission.preventDefault()
    if (!valid || busy) return
    setBusy(true)
    setError('')
    try {
      onSaved(
        await api<EventRecord>(`/events/${event.id}/add-seats`, {
          method: 'POST',
          body: { seats },
        }),
      )
    } catch (failure) {
      setError(errorMessage(failure))
    } finally {
      setBusy(false)
    }
  }
  return (
    <form className="seat-adder" aria-label="Add seats" onSubmit={submit}>
      <label>
        Seats to add
        <input
          type="number"
          min="1"
          step="1"
          max="2147483647"
          value={value}
          onChange={(change) => setValue(change.target.value)}
        />
      </label>
      <button className="button primary" disabled={!valid || busy}>
        {busy ? 'Adding…' : 'Confirm seat addition'}
      </button>
      <button
        type="button"
        className="button quiet"
        onClick={onClose}
        disabled={busy}
      >
        Cancel
      </button>
      {error && <Notice>{error}</Notice>}
    </form>
  )
}
function AdminDashboard() {
  const api = useApi()
  const [events, setEvents] = useState<EventRecord[]>([])
  const [pastEvents, setPastEvents] = useState<EventRecord[]>([])
  const [editor, setEditor] = useState<EventRecord | 'new' | null>(null)
  const [adding, setAdding] = useState<number | null>(null)
  const [deleting, setDeleting] = useState<number | null>(null)
  const [deletingBusy, setDeletingBusy] = useState(false)
  const [busy, setBusy] = useState(true)
  const [error, setError] = useState('')
  const [feedback, setFeedback] = useState('')
  const [version, setVersion] = useState(0)
  useEffect(() => {
    const controller = new AbortController()
    setBusy(true)
    api<EventRecord[]>('/events', { signal: controller.signal })
      .then((result) => {
        if (!controller.signal.aborted) setEvents(result)
      })
      .catch((failure) => {
        if (!controller.signal.aborted) setError(errorMessage(failure))
      })
      .finally(() => {
        if (!controller.signal.aborted) setBusy(false)
      })
    return () => controller.abort()
  }, [api, version])
  function saved(event: EventRecord, message: string) {
    setFeedback(message)
    setError('')
    setEditor(null)
    setAdding(null)
    setPastEvents((previous) => [
      ...previous.filter((item) => item.id !== event.id),
      ...(new Date(event.starts_at).getTime() <= Date.now() ? [event] : []),
    ])
    setEvents((previous) =>
      previous.map((item) => (item.id === event.id ? event : item)),
    )
    setVersion((value) => value + 1)
  }
  async function remove(id: number) {
    setDeletingBusy(true)
    setError('')
    setFeedback('')
    try {
      await api(`/events/${id}`, { method: 'DELETE' })
      setFeedback('Event deleted.')
      setDeleting(null)
      setPastEvents((previous) => previous.filter((item) => item.id !== id))
      setVersion((value) => value + 1)
    } catch (failure) {
      setError(errorMessage(failure))
    } finally {
      setDeletingBusy(false)
    }
  }
  const rows = [
    ...events,
    ...pastEvents.filter(
      (item) => !events.some((event) => event.id === item.id),
    ),
  ]
  return (
    <main id="main-content" className="container">
      <div className="page-intro">
        <div>
          <span className="eyebrow">ADMINISTRATOR WORKSPACE</span>
          <h1>Make something happen.</h1>
          <p className="muted">
            Create experiences. Bring people together. Keep every seat accounted
            for.
          </p>
        </div>
        <button
          className="button primary"
          onClick={() => {
            setEditor('new')
            setFeedback('')
            setError('')
          }}
        >
          Create event
        </button>
      </div>
      {feedback && <Notice kind="success">{feedback}</Notice>}
      {error && <Notice>{error}</Notice>}
      {editor && (
        <EventEditor
          key={editor === 'new' ? 'new' : editor.id}
          event={editor === 'new' ? undefined : editor}
          onClose={() => setEditor(null)}
          onSaved={(event) =>
            saved(event, editor === 'new' ? 'Event created.' : 'Event updated.')
          }
        />
      )}
      <div className="section-heading">
        <div>
          <span className="eyebrow">THE LINEUP</span>
          <h2>
            Manage your events<span className="count-badge">{rows.length}</span>
          </h2>
        </div>
        <button
          className="button secondary"
          disabled={busy}
          onClick={() => {
            setError('')
            setVersion((value) => value + 1)
          }}
        >
          Refresh events
        </button>
      </div>
      {busy ? (
        <Loading label="Loading event management…" />
      ) : rows.length === 0 ? (
        <EmptyState title="Start with a great idea.">
          Create your first event and give people something to look forward to.
        </EmptyState>
      ) : (
        <div className="admin-list">
          {rows.map((event) => (
            <article className="admin-event" key={event.id}>
              <div className="admin-event-overview">
                <div>
                  <div className="admin-event-meta">
                    <span className="category-label">{event.category}</span>
                    <span>{event.event_code}</span>
                  </div>
                  <h2>{event.name}</h2>
                  <p className="event-location">
                    ⌖ <span>{event.venue}</span>
                  </p>
                  <p className="event-date">
                    ◷{' '}
                    <time dateTime={event.starts_at}>
                      {eventDate(event.starts_at)}
                    </time>
                  </p>
                </div>
                <div className="admin-numbers">
                  <span>
                    <strong>{event.seats_available}</strong>seats available
                  </span>
                  <span>
                    <strong>{money(event.ticket_price)}</strong>per ticket
                  </span>
                </div>
              </div>
              <div className="admin-actions">
                <button
                  className="button secondary"
                  onClick={() => {
                    setEditor(event)
                    setError('')
                    setFeedback('')
                  }}
                >
                  Edit event
                </button>
                <button
                  className="button secondary"
                  onClick={() => {
                    setAdding(event.id)
                    setError('')
                    setFeedback('')
                  }}
                >
                  Add seats
                </button>
                <button
                  className="button danger"
                  onClick={() => {
                    setDeleting(event.id)
                    setError('')
                    setFeedback('')
                  }}
                >
                  Delete event
                </button>
              </div>
              {adding === event.id && (
                <SeatAdder
                  event={event}
                  onClose={() => setAdding(null)}
                  onSaved={(result) => saved(result, 'Seats added.')}
                />
              )}
              {deleting === event.id && (
                <div
                  className="delete-confirm"
                  role="group"
                  aria-label="Confirm event deletion"
                >
                  <p>
                    Delete this event? This cannot be undone. Events with
                    booking history are protected.
                  </p>
                  <button
                    className="button danger"
                    onClick={() => void remove(event.id)}
                    disabled={deletingBusy}
                  >
                    {deletingBusy ? 'Deleting…' : 'Confirm deletion'}
                  </button>
                  <button
                    className="button secondary"
                    onClick={() => setDeleting(null)}
                    disabled={deletingBusy}
                  >
                    Keep event
                  </button>
                </div>
              )}
            </article>
          ))}
        </div>
      )}
    </main>
  )
}
export default function AdminPage() {
  const { session } = useAuth()
  if (session?.user.role !== 'admin')
    return (
      <main id="main-content" className="container">
        <Notice>Administrator access required.</Notice>
        <Link to="/events" className="button secondary">
          Return to events
        </Link>
      </main>
    )
  return <AdminDashboard />
}
