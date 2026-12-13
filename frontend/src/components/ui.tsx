import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'
export function Brand() {
  return (
    <Link to="/events" className="brand" aria-label="Gather home">
      <span className="brand-mark">g.</span>
      <span>
        gather<span className="brand-caption">EVENTS & EXPERIENCES</span>
      </span>
    </Link>
  )
}
export function Notice({
  children,
  kind = 'error',
}: {
  children: ReactNode
  kind?: 'error' | 'success'
}) {
  return (
    <div
      className={`notice ${kind}`}
      role={kind === 'error' ? 'alert' : 'status'}
    >
      {children}
    </div>
  )
}
export function Loading({
  label = 'Loading your next good plan…',
}: {
  label?: string
}) {
  return (
    <div className="empty-state" role="status">
      <span className="loading-dot" />
      {label}
    </div>
  )
}
export function EmptyState({
  title,
  children,
}: {
  title: string
  children: ReactNode
}) {
  return (
    <div className="empty-state">
      <span className="empty-icon" aria-hidden="true">
        ✦
      </span>
      <h2>{title}</h2>
      <p>{children}</p>
    </div>
  )
}
