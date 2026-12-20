import { Link } from 'react-router-dom'
import DashboardLayout from '../components/DashboardLayout'
import { EmptyState, PageHeader, SurfaceCard } from '../components/ui'

function PlaceholderContent({ title, eyebrow, description, action, actionTo }) {
  return (
    <>
      <PageHeader eyebrow={eyebrow} title={title} description={description} />
      <SurfaceCard className="placeholder-card">
        <EmptyState title="Placeholder screen" description="This page is part of the frontend foundation. Its real content will be connected in a later step." />
        {action && <Link className="button button-primary" to={actionTo}>{action}</Link>}
      </SurfaceCard>
    </>
  )
}

function PlaceholderPage({ layout = 'public', ...props }) {
  const content = <PlaceholderContent {...props} />
  return layout === 'dashboard' ? <DashboardLayout>{content}</DashboardLayout> : <div className="public-page">{content}</div>
}

export default PlaceholderPage
