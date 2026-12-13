import { NavLink, Navigate, Outlet, Route, Routes } from 'react-router-dom'
import { useAuth } from './auth'
import AdminPage from './pages/AdminPage'
import BookingsPage from './pages/BookingsPage'
import EventsPage from './pages/EventsPage'
import AuthPage from './pages/AuthPage'
import { Brand } from './components/ui'
function Protected() {
  const { session, logout } = useAuth()
  if (!session) return <Navigate to="/login" replace />
  return (
    <div className="app-shell">
      <a className="skip-link" href="#main-content">
        Skip to content
      </a>
      <header className="site-header">
        <div className="header-inner">
          <Brand />
          <nav aria-label="Main navigation">
            <NavLink to="/events">Discover events</NavLink>
            <NavLink to="/bookings">My bookings</NavLink>
            {session.user.role === 'admin' && (
              <NavLink to="/admin">Manage events</NavLink>
            )}
          </nav>
          <button className="button quiet" onClick={() => logout()}>
            Log out
          </button>
        </div>
      </header>
      <Outlet />
      <footer className="site-footer">
        <span>
          gather<span className="footer-dot">.</span>
        </span>
        <p>Less routine. More memories.</p>
        <small>Incubyte Event Ticket Booking System · INR</small>
      </footer>
    </div>
  )
}
export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<AuthPage />} />
      <Route path="/register" element={<AuthPage register />} />
      <Route element={<Protected />}>
        <Route path="/events" element={<EventsPage />} />
        <Route path="/bookings" element={<BookingsPage />} />
        <Route path="/admin" element={<AdminPage />} />
        <Route path="*" element={<Navigate to="/events" replace />} />
      </Route>
    </Routes>
  )
}
