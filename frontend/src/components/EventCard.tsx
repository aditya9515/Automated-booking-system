import type { ReactNode } from 'react'
import type { EventRecord } from '../types'
import { eventDate, money } from '../format'
export default function EventCard({
  event,
  children,
}: {
  event: EventRecord
  children?: ReactNode
}) {
  const date = new Date(event.starts_at)
  const colors = ['moss', 'plum', 'sunset', 'ocean']
  return (
    <article className="event-card">
      <div
        className={`event-art ${colors[event.id % colors.length]}`}
        aria-hidden="true"
      >
        <span className="art-ring one" />
        <span className="art-ring two" />
        <span className="art-spark">✳</span>
        <span className="art-category">{event.category}</span>
        <span className="date-tile">
          <strong>{date.getDate()}</strong>
          {date.toLocaleString('en-IN', { month: 'short' }).toUpperCase()}
        </span>
      </div>
      <div className="event-card-body">
        <div className="card-meta">
          <span className="category-label">{event.category}</span>
          <span
            className={`availability ${event.seats_available === 0 ? 'sold-out' : ''}`}
          >
            {event.seats_available === 0
              ? 'Sold out'
              : `${event.seats_available} seats available`}
          </span>
        </div>
        <h2>{event.name}</h2>
        <p className="event-location">
          <span aria-hidden="true">⌖</span> <span>{event.venue}</span>
        </p>
        <p className="event-date">
          <span aria-hidden="true">◷</span>{' '}
          <time dateTime={event.starts_at}>{eventDate(event.starts_at)}</time>
        </p>
        <div className="card-price">
          <span>
            <small>PER TICKET</small>
            <strong>{money(event.ticket_price)}</strong>
          </span>
          <span className="event-code">{event.event_code}</span>
        </div>
        {children}
      </div>
    </article>
  )
}
