import { Link } from 'react-router-dom'
import { PageHeader, SurfaceCard } from './ui'

function AuthShell({ eyebrow, title, description, children, footerText, footerLink, footerLabel }) {
  return (
    <div className="auth-page">
      <div className="auth-intro">
        <PageHeader eyebrow={eyebrow} title={title} description={description} />
        <p className="auth-note">A calm, focused place to start your quiz journey.</p>
      </div>
      <SurfaceCard className="auth-card">
        {children}
        <p className="auth-footer">{footerText} <Link to={footerLink}>{footerLabel}</Link></p>
      </SurfaceCard>
    </div>
  )
}

export default AuthShell
