import { Link } from 'react-router-dom'
import { PageHeader, SurfaceCard } from '../components/ui'

function AccessDeniedPage() {
  return (
    <div className="public-page access-denied-page">
      <PageHeader eyebrow="Access denied" title="You do not have access to this area" description="This section is available only to QuizMaster administrators." />
      <SurfaceCard className="access-denied-card">
        <p>Return to your dashboard to continue.</p>
        <Link className="button button-primary" to="/dashboard">Back to dashboard</Link>
      </SurfaceCard>
    </div>
  )
}

export default AccessDeniedPage
