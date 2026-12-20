import { useEffect, useState } from 'react'
import { Link, useLocation, useNavigate, useParams } from 'react-router-dom'
import DashboardLayout from '../components/DashboardLayout'
import { BackLink, EmptyState, ErrorState, LoadingState, SurfaceCard } from '../components/ui'
import { useAuth } from '../hooks/useAuth'
import { api } from '../services/api'

function formatTime(seconds) {
  if (!seconds) return 'No time limit'
  const minutes = Math.round(seconds / 60)
  return `${minutes} min${minutes === 1 ? '' : 's'}`
}

function QuizInstructionsPage() {
  const { quizId } = useParams()
  const { accessToken, signOut } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [quiz, setQuiz] = useState(null)
  const [questions, setQuestions] = useState([])
  const [loading, setLoading] = useState(true)
  const [starting, setStarting] = useState(false)
  const [error, setError] = useState('')
  const [startError, setStartError] = useState('')

  useEffect(() => {
    let cancelled = false

    async function loadInstructions() {
      setLoading(true)
      setError('')
      try {
        const [quizData, questionData] = await Promise.all([
          api.get(`/quizzes/${quizId}`),
          api.get(`/quizzes/${quizId}/questions`),
        ])
        if (!cancelled) {
          setQuiz(quizData)
          setQuestions(questionData)
        }
      } catch (requestError) {
        if (cancelled) return
        if (requestError.status === 401) {
          signOut()
          navigate('/login', { replace: true, state: { from: location } })
        } else {
          setError(requestError.status === 404 ? 'This quiz does not exist or is not currently published.' : requestError.message)
        }
      } finally {
        if (!cancelled) setLoading(false)
      }
    }

    loadInstructions()
    return () => { cancelled = true }
  }, [location, navigate, quizId, signOut])

  const startQuiz = async () => {
    if (!questions.length || starting) return
    setStarting(true)
    setStartError('')
    try {
      const attempt = await api.post(`/quizzes/${quizId}/attempts`, {}, { headers: { Authorization: `Bearer ${accessToken}` } })
      navigate(`/quiz/${quizId}/questions?attempt_id=${attempt.id}`)
    } catch (requestError) {
      if (requestError.status === 401) {
        signOut()
        navigate('/login', { replace: true, state: { from: location } })
      } else {
        setStartError(requestError.status === 404 ? 'This quiz is no longer available.' : requestError.message)
      }
    } finally {
      setStarting(false)
    }
  }

  return (
    <DashboardLayout>
      {loading && <SurfaceCard><LoadingState /></SurfaceCard>}
      {!loading && error && <SurfaceCard><ErrorState message={error} /><Link className="button button-quiet retry-button" to="/quizzes">Back to quizzes</Link></SurfaceCard>}
      {!loading && !error && quiz && <div className="instructions-page">
        <BackLink to="/quizzes" label="← Back to Quiz Library" />
        <section className="instructions-hero"><div><p className="eyebrow">Quiz instructions</p><h1>{quiz.title}</h1><p className="instructions-description">{quiz.description || 'Test your knowledge with this published QuizMaster quiz.'}</p></div><div className="instructions-badge" aria-hidden="true">✦</div></section>
        <div className="quiz-detail-meta">
          <div className="quiz-meta-card"><strong>Category</strong><span>{quiz.category?.name || 'Uncategorized'}</span></div>
          <div className="quiz-meta-card"><strong>Difficulty</strong><em className="difficulty-badge">{quiz.difficulty}</em></div>
          <div className="quiz-meta-card"><strong>Duration</strong><span>{formatTime(quiz.time_limit_seconds)}</span></div>
          <div className="quiz-meta-card"><strong>Questions</strong><span>{questions.length} {questions.length === 1 ? 'question' : 'questions'}</span></div>
        </div>
        <SurfaceCard className="instructions-card">
          <p className="eyebrow">Before you begin</p><h2>How this quiz works</h2>
          <ul className="instructions-list"><li>Read each question carefully and choose the best answer.</li><li>Your answers are checked when you submit the quiz.</li><li>Keep an eye on the time limit if one is shown above.</li><li>You can review your result after submitting the attempt.</li></ul>
          {questions.length === 0 && <div className="instructions-empty"><EmptyState title="This quiz has no questions yet" description="It cannot be started until questions are added." /></div>}
          {startError && <div className="form-alert" role="alert">{startError}</div>}
          <div className="instructions-actions">
            <button className={`button button-primary instructions-start${questions.length === 0 ? ' is-disabled' : ''}`} type="button" disabled={!questions.length || starting} onClick={startQuiz}>{starting ? 'Starting quiz…' : 'Start quiz'} <span aria-hidden="true">→</span></button>
          </div>
        </SurfaceCard>
      </div>}
    </DashboardLayout>
  )
}

export default QuizInstructionsPage
