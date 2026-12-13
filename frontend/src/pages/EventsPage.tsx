import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { useApi } from '../auth'
import { errorMessage } from '../api'
import type { EventRecord } from '../types'
import BookingForm from '../components/BookingForm'
import EventCard from '../components/EventCard'
import { EmptyState, Loading, Notice } from '../components/ui'
const filterFields = [
  { key: 'name', label: 'Event name', placeholder: 'What are you into?' },
  { key: 'venue', label: 'Venue', placeholder: 'City or venue' },
  { key: 'category', label: 'Category', placeholder: 'e.g. concert' },
  { key: 'date_from', label: 'From date and time', type: 'datetime-local' },
  { key: 'date_to', label: 'To date and time', type: 'datetime-local' },
  {
    key: 'min_price',
    label: 'Minimum price',
    type: 'number',
    placeholder: '₹ 0',
  },
  {
    key: 'max_price',
    label: 'Maximum price',
    type: 'number',
    placeholder: 'Any price',
  },
]
export default function EventsPage() {
  const api = useApi()
  const [events, setEvents] = useState<EventRecord[]>([])
  const [query, setQuery] = useState('')
  const [version, setVersion] = useState(0)
  const [busy, setBusy] = useState(true)
  const [error, setError] = useState('')
  const [feedback, setFeedback] = useState<{
    text: string
    success: boolean
  } | null>(null)
  useEffect(() => {
    const controller = new AbortController()
    setBusy(true)
    setError('')
    api<EventRecord[]>(query ? `/events/search?${query}` : '/events', {
      signal: controller.signal,
    })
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
  }, [api, query, version])
  function search(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const params = new URLSearchParams()
    for (const [key, raw] of new FormData(event.currentTarget)) {
      const value = String(raw).trim()
      if (value)
        params.set(
          key,
          key.startsWith('date_') ? new Date(value).toISOString() : value,
        )
    }
    setQuery(params.toString())
    setVersion((value) => value + 1)
  }
  return (
    <main id="main-content" className="container">
      <section className="discovery-hero">
        <div className="hero-copy">
          <span className="eyebrow">
            <span className="live-dot" /> MORE EXPERIENCES. MORE YOU.
          </span>
          <h1>
            Good plans
            <br />
            start <em>here.</em>
          </h1>
          <p>
            Find your crowd. Discover something new.
            <br />
            Make your next free day a great one.
          </p>
          <a className="hero-link" href="#events-list">
            Explore upcoming events <span aria-hidden="true">↘</span>
          </a>
        </div>
        <div className="hero-art" aria-hidden="true">
          <span className="hero-orbit" />
          <span className="hero-flower">✳</span>
          <div className="hero-ticket">
            <span>GATHER / ADMIT ONE</span>
            <strong>
              Be there.
              <br />
              Be present.
            </strong>
            <span className="hero-ticket-bottom">
              GOOD TIMES AHEAD <b>↗</b>
            </span>
          </div>
          <span className="hero-sticker">
            GO OUT.
            <br />
            FEEL GOOD.
          </span>
        </div>
      </section>
      <section aria-label="Find your next event" className="filters-panel">
        <div className="filters-heading">
          <h2>Find your next good plan</h2>
          <span>All prices in INR · Times in your local timezone</span>
        </div>
        <form onSubmit={search} className="filter-form">
          {filterFields.map((field) => (
            <label key={field.key}>
              {field.label}
              <input
                name={field.key}
                type={field.type || 'text'}
                placeholder={field.placeholder}
                min={field.type === 'number' ? '0' : undefined}
                step={field.type === 'number' ? '.01' : undefined}
              />
            </label>
          ))}
          <div className="filter-actions">
            <button className="button primary" type="submit">
              Search events <span aria-hidden="true">↗</span>
            </button>
            <button
              className="button quiet"
              type="reset"
              onClick={() => {
                setQuery('')
                setVersion((value) => value + 1)
              }}
            >
              Clear filters
            </button>
          </div>
        </form>
      </section>
      <section id="events-list" className="events-section">
        <div className="section-heading">
          <div>
            <span className="eyebrow">MAKE A LITTLE ROOM FOR FUN</span>
            <h2>
              Upcoming events
              <span className="count-badge">{busy ? '…' : events.length}</span>
            </h2>
          </div>
          <button
            className="button secondary"
            onClick={() => setVersion((value) => value + 1)}
            disabled={busy}
          >
            Refresh events
          </button>
        </div>
        {feedback && (
          <Notice kind={feedback.success ? 'success' : 'error'}>
            {feedback.text}
          </Notice>
        )}
        {busy ? (
          <Loading />
        ) : error ? (
          <Notice>{error}</Notice>
        ) : events.length === 0 ? (
          <EmptyState title="No events found.">
            Try a different search or check back soon. Good things are on their
            way.
          </EmptyState>
        ) : (
          <div className="event-grid">
            {events.map((event) => (
              <EventCard key={event.id} event={event}>
                <BookingForm
                  event={event}
                  onResult={(text, success) => {
                    setFeedback({ text, success })
                    setVersion((value) => value + 1)
                  }}
                />
              </EventCard>
            ))}
          </div>
        )}
      </section>
    </main>
  )
}
