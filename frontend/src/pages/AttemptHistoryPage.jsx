import { useEffect, useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import DashboardLayout from '../components/DashboardLayout'
import { BackLink, EmptyState, ErrorState, LoadingState, SurfaceCard } from '../components/ui'
import { useAuth } from '../hooks/useAuth'
import { api } from '../services/api'

const PAGE_SIZE = 10

function formatDate(value) {
  return new Intl.DateTimeFormat(undefined, { month: 'short', day: 'numeric', year: 'numeric' }).format(new Date(value))
}

function AttemptHistoryPage() {
  const { accessToken, signOut } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [attempts, setAttempts] = useState([])
  const [offset, setOffset] = useState(0)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [retryKey, setRetryKey] = useState(0)

  useEffect(() => {
    let cancelled = false
    async function loadHistory() {
      setLoading(true)
      setError('')
      try {
        const data = await api.get(`/users/me/attempts?limit=${PAGE_SIZE}&offset=${offset}`, { headers: { Authorization: `Bearer ${accessToken}` } })
        if (!cancelled) setAttempts(data)
      } catch (requestError) {
        if (cancelled) return
        if (requestError.status === 401) {
          signOut()
          navigate('/login', { replace: true, state: { from: location } })
        } else setError(requestError.message)
      } finally {
        if (!cancelled) setLoading(false)
      }
    }
    loadHistory()
    return () => { cancelled = true }
  }, [accessToken, location, navigate, offset, retryKey, signOut])

  const nextPage = () => setOffset((current) => current + PAGE_SIZE)
  const previousPage = () => setOffset((current) => Math.max(0, current - PAGE_SIZE))
  const hasNextPage = attempts.length === PAGE_SIZE

  return (
    <DashboardLayout>
      <div className="history-page">
        <BackLink to="/dashboard" />
        <header className="page-header"><p className="eyebrow">Your activity</p><h1>Attempt history</h1><p className="page-description">Review your completed and in-progress quiz attempts.</p></header>
        {loading && <SurfaceCard><LoadingState /></SurfaceCard>}
        {!loading && error && <SurfaceCard><ErrorState message={error} /><button className="button button-primary retry-button" type="button" onClick={() => setRetryKey((key) => key + 1)}>Try again</button></SurfaceCard>}
        {!loading && !error && attempts.length === 0 && <SurfaceCard><EmptyState title={offset ? 'No more attempts' : 'No attempts yet'} description={offset ? 'There are no attempts on this page.' : 'Start a quiz and your attempts will appear here.'} /></SurfaceCard>}
        {!loading && !error && attempts.length > 0 && <>
          <div className="history-summary"><strong>Showing {attempts.length} attempt{attempts.length === 1 ? '' : 's'}</strong><span>Page {Math.floor(offset / PAGE_SIZE) + 1}</span></div>
          <SurfaceCard className="history-card"><div className="history-table" role="table" aria-label="Quiz attempt history"><div className="history-row history-heading" role="row"><span>Quiz</span><span>Date</span><span>Score</span><span>Percentage</span><span>Status</span><span>Action</span></div>{attempts.map((attempt) => <div className="history-row" role="row" key={attempt.attempt_id}><span className="history-quiz"><strong>{attempt.quiz_title}</strong><small>Attempt #{attempt.attempt_id}</small></span><span data-label="Date">{formatDate(attempt.started_at)}</span><span data-label="Score">{attempt.score === null ? '—' : `${attempt.score} / ${attempt.maximum_possible_score}`}</span><span data-label="Percentage">{attempt.percentage === null ? '—' : `${attempt.percentage}%`}</span><span data-label="Status"><em className={`status-pill status-${attempt.status}`}>{attempt.status.replace('_', ' ')}</em></span><span data-label="Action">{attempt.status === 'completed' ? <Link className="history-action" to={`/quiz/${attempt.quiz_id}/result?attempt_id=${attempt.attempt_id}`}>View result</Link> : <span className="history-unavailable">In progress</span>}</span></div>)}</div></SurfaceCard>
        </>}
        {!loading && !error && (attempts.length > 0 || offset > 0) && <nav className="history-pagination" aria-label="Attempt history pagination"><button className="button button-quiet" type="button" onClick={previousPage} disabled={offset === 0}>Previous</button><span>Page {Math.floor(offset / PAGE_SIZE) + 1}</span><button className="button button-quiet" type="button" onClick={nextPage} disabled={!hasNextPage}>Next</button></nav>}
      </div>
    </DashboardLayout>
  )
}

export default AttemptHistoryPage
