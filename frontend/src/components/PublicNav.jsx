import { useState } from 'react'
import { NavLink } from 'react-router-dom'
import { useAuth } from '../hooks/useAuth'

const links = [
  { to: '/dashboard', label: 'Dashboard' },
  { to: '/quizzes', label: 'Quizzes' },
  { to: '/history', label: 'History' },
  { to: '/admin', label: 'Admin' },
]

function PublicNav() {
  const [menuOpen, setMenuOpen] = useState(false)
  const { isAuthenticated, isLoading, user } = useAuth()
  const closeMenu = () => setMenuOpen(false)
  const visibleLinks = links.filter(
    (link) => link.to !== '/admin' || (isAuthenticated && user?.role === 'admin'),
  )

  return (
    <header className="site-header">
      <NavLink className="brand" to="/dashboard" onClick={closeMenu}>Quiz<span>Master</span></NavLink>
      <button className="menu-toggle" type="button" aria-expanded={menuOpen} aria-controls="main-navigation" aria-label={menuOpen ? 'Close navigation menu' : 'Open navigation menu'} onClick={() => setMenuOpen((open) => !open)}>
        <span /><span /><span />
      </button>
      <div id="main-navigation" className={`navigation-area${menuOpen ? ' is-open' : ''}`}>
        <nav className="main-nav" aria-label="Main navigation">
          {visibleLinks.map((link) => <NavLink key={link.to} to={link.to} onClick={closeMenu}>{link.label}</NavLink>)}
        </nav>
        {!isLoading && !isAuthenticated && (
          <div className="header-actions">
            <NavLink className="button button-quiet" to="/login" onClick={closeMenu}>Log in</NavLink>
            <NavLink className="button button-primary" to="/register" onClick={closeMenu}>Register</NavLink>
          </div>
        )}
      </div>
    </header>
  )
}

export default PublicNav
