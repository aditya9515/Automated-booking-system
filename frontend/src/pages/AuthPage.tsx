import { useState } from 'react'
import type { FormEvent } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { apiRequest, errorMessage } from '../api'
import { useAuth } from '../auth'
import { Brand, Notice } from '../components/ui'
export default function AuthPage({ register = false }: { register?: boolean }) {
  const { session, login, notice } = useAuth()
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [registered, setRegistered] = useState(false)
  if (session) return <Navigate to="/events" replace />
  async function submit(event: FormEvent) {
    event.preventDefault()
    setError('')
    if (
      register &&
      (Array.from(password).length < 15 || Array.from(password).length > 128)
    ) {
      setError('Password must contain between 15 and 128 characters.')
      return
    }
    setBusy(true)
    try {
      if (register) {
        await apiRequest('/auth/register', {
          method: 'POST',
          body: { email, password },
        })
        setPassword('')
        setRegistered(true)
        navigate('/login', { state: { registered: true } })
      } else {
        await login(email, password)
        setPassword('')
        navigate('/events', { replace: true })
      }
    } catch (failure) {
      setError(errorMessage(failure))
    } finally {
      setBusy(false)
    }
  }
  return (
    <div className="auth-layout">
      <aside className="auth-story">
        <Brand />
        <div>
          <span className="eyebrow">
            A LITTLE LESS SCROLLING. A LOT MORE LIVING.
          </span>
          <h1>
            Good times.
            <br />
            Great company.
            <br />
            <em>Your next chapter.</em>
          </h1>
          <p>
            Discover something worth showing up for. Your next memorable
            experience starts with a ticket.
          </p>
          <div className="ticket-art" aria-hidden="true">
            <span className="ticket-star">✳</span>
            <span>
              ADMIT ONE
              <br />
              <strong>To a good time.</strong>
            </span>
            <span className="ticket-barcode">|||| ||| |||||| || |||</span>
          </div>
        </div>
        <small>Incubyte Event Ticket Booking System</small>
      </aside>
      <main className="auth-main">
        <div className="auth-form">
          <span className="eyebrow">YOUR NEXT EXPERIENCE STARTS HERE</span>
          <h1>{register ? 'Join the good times.' : 'Welcome back.'}</h1>
          <p className="muted">
            {register
              ? 'Create an account and make room for something new.'
              : 'Sign in to discover events and manage your plans.'}
          </p>
          {notice && <Notice>{notice}</Notice>}
          {registered && (
            <Notice kind="success">
              Account created. Sign in to get started.
            </Notice>
          )}
          {error && <Notice>{error}</Notice>}
          <form onSubmit={submit}>
            <label>
              Email address
              <input
                type="email"
                autoComplete="email"
                required
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                placeholder="you@example.com"
              />
            </label>
            <label>
              Password
              <input
                type="password"
                autoComplete={register ? 'new-password' : 'current-password'}
                required
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                aria-describedby={register ? 'password-help' : undefined}
              />
            </label>
            {register && (
              <p id="password-help" className="form-hint">
                15–128 characters. Spaces and Unicode are welcome.
              </p>
            )}
            <button
              type="submit"
              className="button primary full"
              disabled={busy}
            >
              {busy ? 'Please wait…' : register ? 'Create account' : 'Sign in'}
              <span aria-hidden="true">↗</span>
            </button>
          </form>
          <p className="auth-switch">
            {register ? 'Already part of the crowd?' : 'New around here?'}{' '}
            <Link to={register ? '/login' : '/register'}>
              {register ? 'Sign in' : 'Create an account'}
            </Link>
          </p>
          <p className="form-hint">
            Simple plans. Secure bookings. No payment required.
          </p>
        </div>
      </main>
    </div>
  )
}
