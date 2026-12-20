import { useEffect, useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import DashboardLayout from '../components/DashboardLayout'
import { EmptyState, ErrorState, LoadingState, SurfaceCard } from '../components/ui'
import { useAuth } from '../hooks/useAuth'
import { api } from '../services/api'

function formatDate(value) {
  if (!value) return 'Not completed'
  return new Intl.DateTimeFormat(undefined, { month: 'short', day: 'numeric', year: 'numeric' }).format(new Date(value))
}

function DashboardPage() {
  const { accessToken, signOut, user } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [quizzes, setQuizzes] = useState([])
  const [attempts, setAttempts] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [refreshKey, setRefreshKey] = useState(0)

  useEffect(() => {
    let cancelled = false
    const headers = { Authorization: `Bearer ${accessToken}` }

    async function loadDashboard() {
      setLoading(true)
      setError('')
      try {
        const [quizData, attemptData] = await Promise.all([
          api.get('/quizzes'),
          api.get('/users/me/attempts?limit=5&offset=0', { headers }),
        ])
        if (!cancelled) {
          setQuizzes(quizData)
          setAttempts(attemptData)
        }
      } catch (requestError) {
        if (cancelled) return
        if (requestError.status === 401) {
          signOut()
          navigate('/login', { replace: true, state: { from: location } })
          return
        }
        setError(requestError.message)
      } finally {
        if (!cancelled) setLoading(false)
      }
    }

    loadDashboard()
    return () => { cancelled = true }
  }, [accessToken, location, navigate, refreshKey, signOut])

  const completedCount = attempts.filter((attempt) => attempt.status === 'completed').length

  return (
    <DashboardLayout>
      <section className="dashboard-welcome">
        <div>
          <p className="eyebrow">Personal space</p>
          <h1>Welcome back, {user?.name || 'there'}.</h1>
          <p>Keep learning at your own pace. Your latest activity is below.</p>
        </div>
        <Link className="button button-primary" to="/quizzes">Browse quizzes</Link>
      </section>

      {loading && <SurfaceCard><LoadingState /></SurfaceCard>}
      {!loading && error && <SurfaceCard><ErrorState message={error} /><button className="button button-primary retry-button" type="button" onClick={() => setRefreshKey((key) => key + 1)}>Try again</button></SurfaceCard>}
      {!loading && !error && <>
        <section className="dashboard-stats" aria-label="Your quiz summary">
          <SurfaceCard className="stat-card"><span className="stat-label">Completed quizzes</span><strong>{completedCount}</strong><small>Based on your attempts</small></SurfaceCard>
          <SurfaceCard className="stat-card"><span className="stat-label">Available quizzes</span><strong>{quizzes.length}</strong><small>Published and ready to try</small></SurfaceCard>
        </section>
        <section className="dashboard-grid">
          <SurfaceCard className="dashboard-section-card">
            <div className="section-heading"><div><p className="eyebrow">Keep going</p><h2>Available quizzes</h2></div><Link to="/quizzes">View all</Link></div>
            {quizzes.length === 0 ? <EmptyState title="No quizzes available yet" description="Published quizzes will appear here when they are ready." /> : <div className="quiz-list">{quizzes.slice(0, 3).map((quiz) => <Link className="quiz-list-item" key={quiz.id} to={`/quiz/${quiz.id}/attempt`}><span className="quiz-list-icon" aria-hidden="true">✦</span><span><strong>{quiz.title}</strong><small>{quiz.category?.name || 'Uncategorized'} · {quiz.difficulty}</small></span><span className="list-arrow" aria-hidden="true">→</span></Link>)}</div>}
          </SurfaceCard>
          <SurfaceCard className="dashboard-section-card">
            <div className="section-heading"><div><p className="eyebrow">Your activity</p><h2>Recent attempts</h2></div><Link to="/history">View history</Link></div>
            {attempts.length === 0 ? <EmptyState title="No attempts yet" description="Start a quiz to see your progress here." /> : <div className="attempt-list">{attempts.map((attempt) => <div className="attempt-item" key={attempt.attempt_id}><div><strong>{attempt.quiz_title}</strong><small>{formatDate(attempt.started_at)}</small></div><div className="attempt-result"><span className={`status-pill status-${attempt.status}`}>{attempt.status.replace('_', ' ')}</span><strong>{attempt.score === null ? '—' : `${attempt.score} pts`}</strong><small>{attempt.percentage === null ? 'In progress' : `${attempt.percentage}%`}</small></div></div>)}</div>}
          </SurfaceCard>
        </section>
      </>}
    </DashboardLayout>
  )
}

export default DashboardPage
