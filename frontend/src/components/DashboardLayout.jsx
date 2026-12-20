import { NavLink, useNavigate } from 'react-router-dom'
import { useAuth } from '../hooks/useAuth'

const allSidebarLinks = [
  { to: '/dashboard', label: 'Overview', icon: '◈' },
  { to: '/quizzes', label: 'Browse quizzes', icon: '▣' },
  { to: '/history', label: 'Attempt history', icon: '◷' },
  { to: '/admin', label: 'Admin area', icon: '◇' },
]

function DashboardLayout({ children }) {
  const navigate = useNavigate()
  const { user, signOut } = useAuth()
  const sidebarLinks = allSidebarLinks.filter((link) => link.to !== '/admin' || user?.role === 'admin')

  const handleLogout = () => {
    signOut()
    navigate('/login', { replace: true })
  }

  return (
    <div className="dashboard-layout">
      <aside className="dashboard-sidebar" aria-label="Dashboard navigation">
        <p className="sidebar-label">Workspace</p>
        <nav className="sidebar-nav">
          {sidebarLinks.map((link) => <NavLink key={link.to} to={link.to} end={link.to === '/dashboard'}><span className="sidebar-icon" aria-hidden="true">{link.icon}</span>{link.label}</NavLink>)}
        </nav>
        <div className="sidebar-account">
          <p className="account-label">Signed in as</p>
          {user ? <><strong>{user.name}</strong><small>{user.email}</small></> : <small>Loading profile…</small>}
          <button className="logout-button" type="button" onClick={handleLogout}>Log out</button>
        </div>
      </aside>
      <section className="dashboard-content">{children}</section>
    </div>
  )
}

export default DashboardLayout
