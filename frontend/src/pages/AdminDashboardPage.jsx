import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import DashboardLayout from '../components/DashboardLayout'
import { BackLink, EmptyState, ErrorState, LoadingState, PageHeader, SurfaceCard } from '../components/ui'
import { useAuth } from '../hooks/useAuth'
import { api } from '../services/api'

function AdminDashboardPage() {
  const { user } = useAuth()
  const [categories, setCategories] = useState([])
  const [quizzes, setQuizzes] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [retryKey, setRetryKey] = useState(0)

  useEffect(() => {
    let cancelled = false
    async function loadOverview() {
      setLoading(true)
      setError('')
      try {
        const [categoryData, quizData] = await Promise.all([api.get('/categories'), api.get('/quizzes')])
        if (!cancelled) {
          setCategories(categoryData)
          setQuizzes(quizData)
        }
      } catch (requestError) {
        if (!cancelled) setError(requestError.message)
      } finally {
        if (!cancelled) setLoading(false)
      }
    }
    loadOverview()
    return () => { cancelled = true }
  }, [retryKey])

  return (
    <DashboardLayout>
      <div className="admin-overview-page">
        <BackLink to="/dashboard" />
        <PageHeader eyebrow="Administration" title={`Welcome back, ${user?.name || 'administrator'}.`} description="Manage QuizMaster content and keep your quiz library organized." />
        {loading && <SurfaceCard><LoadingState /></SurfaceCard>}
        {!loading && error && <SurfaceCard><ErrorState message={error} /><button className="button button-primary retry-button" type="button" onClick={() => setRetryKey((key) => key + 1)}>Try again</button></SurfaceCard>}
        {!loading && !error && <>
          <section className="admin-stat-grid" aria-label="Admin overview counts"><SurfaceCard className="admin-stat-card"><span>Published quizzes</span><strong>{quizzes.length}</strong><small>Visible in the quiz library</small></SurfaceCard><SurfaceCard className="admin-stat-card"><span>Categories</span><strong>{categories.length}</strong><small>Available across the platform</small></SurfaceCard></section>
          <section className="admin-overview-grid">
            <SurfaceCard className="admin-list-card"><div className="section-heading"><div><p className="eyebrow">Content</p><h2>Published quizzes</h2></div><Link to="/admin/quizzes">Manage quizzes</Link></div>{quizzes.length === 0 ? <EmptyState title="No published quizzes" description="Published quizzes will appear here once they are ready." /> : <div className="admin-item-list">{quizzes.map((quiz) => <div className="admin-item" key={quiz.id}><span className="admin-item-mark" aria-hidden="true">✦</span><div><strong>{quiz.title}</strong><small>{quiz.category?.name || 'Uncategorized'} · {quiz.difficulty}</small></div></div>)}</div>}</SurfaceCard>
            <SurfaceCard className="admin-list-card"><div className="section-heading"><div><p className="eyebrow">Organization</p><h2>Categories</h2></div><Link to="/admin/categories">Manage categories</Link></div>{categories.length === 0 ? <EmptyState title="No categories yet" description="Categories will appear here once they are created." /> : <div className="admin-item-list">{categories.map((category) => <div className="admin-item" key={category.id}><span className="admin-category-mark" aria-hidden="true">#</span><div><strong>{category.name}</strong><small>{category.description || 'No description provided.'}</small></div></div>)}</div>}</SurfaceCard>
          </section>
        </>}
      </div>
    </DashboardLayout>
  )
}

export default AdminDashboardPage
