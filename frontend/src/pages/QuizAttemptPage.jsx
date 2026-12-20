import { useCallback, useEffect, useRef, useState } from 'react'
import { Link, useLocation, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import DashboardLayout from '../components/DashboardLayout'
import { ErrorState, LoadingState, SurfaceCard } from '../components/ui'
import { useAuth } from '../hooks/useAuth'
import { api } from '../services/api'

function formatCountdown(seconds) {
  const minutes = Math.floor(seconds / 60).toString().padStart(2, '0')
  const remainder = (seconds % 60).toString().padStart(2, '0')
  return `${minutes}:${remainder}`
}

function QuizAttemptPage() {
  const { quizId } = useParams()
  const [searchParams] = useSearchParams()
  const attemptId = searchParams.get('attempt_id')
  const { accessToken, signOut } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [quiz, setQuiz] = useState(null)
  const [questions, setQuestions] = useState([])
  const [currentIndex, setCurrentIndex] = useState(0)
  const [answers, setAnswers] = useState({})
  const [remainingSeconds, setRemainingSeconds] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [submitError, setSubmitError] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [confirmingSubmit, setConfirmingSubmit] = useState(false)
  const [timeExpired, setTimeExpired] = useState(false)
  const answersRef = useRef(answers)
  const submittingRef = useRef(false)

  useEffect(() => { answersRef.current = answers }, [answers])

  const handleAuthError = useCallback((requestError) => {
    if (requestError.status === 401) {
      signOut()
      navigate('/login', { replace: true, state: { from: location } })
      return true
    }
    return false
  }, [location, navigate, signOut])

  const submitAnswers = useCallback(async (fromTimer = false) => {
    if (submittingRef.current || !attemptId) return
    const selections = Object.entries(answersRef.current).map(([questionId, selectedOptionId]) => ({
      question_id: Number(questionId),
      selected_option_id: Number(selectedOptionId),
    }))
    if (!selections.length) {
      setSubmitError(fromTimer ? 'Time expired before an answer was selected. No submission was sent.' : 'Select at least one answer before submitting.')
      return
    }

    submittingRef.current = true
    setSubmitting(true)
    setSubmitError('')
    try {
      await api.post(`/attempts/${attemptId}/answers`, { answers: selections }, { headers: { Authorization: `Bearer ${accessToken}` } })
      navigate(`/quiz/${quizId}/result?attempt_id=${attemptId}`, { replace: true })
    } catch (requestError) {
      if (handleAuthError(requestError)) return
      const message = requestError.message || (requestError.status === 409 ? 'This attempt has already been completed or cannot be changed.' : 'Unable to submit quiz.')
      if (message.toLowerCase().includes('expired')) {
        setTimeExpired(true)
      }
      setSubmitError(message)
      submittingRef.current = false
      setSubmitting(false)
    }
  }, [accessToken, attemptId, handleAuthError, navigate, quizId])

  useEffect(() => {
    let cancelled = false
    async function loadAttempt() {
      if (!attemptId) {
        setError('This quiz attempt is missing. Return to the instructions and start again.')
        setLoading(false)
        return
      }
      try {
        const [quizData, questionData, attemptData] = await Promise.all([
          api.get(`/quizzes/${quizId}`),
          api.get(`/quizzes/${quizId}/questions`),
          api.get(`/attempts/${attemptId}`, { headers: { Authorization: `Bearer ${accessToken}` } }),
        ])
        if (!cancelled) {
          setQuiz(quizData)
          setQuestions(questionData)
          setRemainingSeconds(attemptData.remaining_seconds)
          if (attemptData.status !== 'in_progress') {
            setError('This quiz attempt has already been completed.')
          } else if (attemptData.is_expired) {
            setTimeExpired(true)
            setSubmitError('Time limit expired. This quiz attempt can no longer be submitted.')
          } else if (!questionData.length) {
            setError('This quiz has no questions available.')
          }
        }
      } catch (requestError) {
        if (!cancelled && !handleAuthError(requestError)) setError(requestError.status === 404 ? 'This quiz is missing or no longer published.' : requestError.message)
      } finally {
        if (!cancelled) setLoading(false)
      }
    }
    loadAttempt()
    return () => { cancelled = true }
  }, [accessToken, attemptId, handleAuthError, quizId])

  useEffect(() => {
    if (remainingSeconds === null || remainingSeconds <= 0 || timeExpired || loading || error || submitting) return undefined
    const timer = window.setInterval(() => {
      setRemainingSeconds((seconds) => {
        if (seconds <= 1) {
          window.clearInterval(timer)
          setTimeExpired(true)
          void submitAnswers(true)
          return 0
        }
        return seconds - 1
      })
    }, 1000)
    return () => window.clearInterval(timer)
  }, [error, loading, remainingSeconds, submitAnswers, submitting, timeExpired])

  const currentQuestion = questions[currentIndex]
  const answeredCount = Object.keys(answers).length
  const progressPercent = questions.length ? Math.round((answeredCount / questions.length) * 100) : 0
  const chooseAnswer = (optionId) => setAnswers((current) => ({ ...current, [currentQuestion.id]: optionId }))
  const goToQuestion = (index) => {
    setConfirmingSubmit(false)
    setCurrentIndex(index)
  }
  const openSubmitConfirmation = () => {
    setSubmitError('')
    setConfirmingSubmit(true)
  }
  const confirmSubmit = () => {
    setConfirmingSubmit(false)
    void submitAnswers()
  }

  return (
    <DashboardLayout>
      {loading && <SurfaceCard><LoadingState /></SurfaceCard>}
      {!loading && error && <SurfaceCard><ErrorState message={error} /><Link className="button button-quiet retry-button" to={`/quiz/${quizId}/attempt`}>Back to instructions</Link></SurfaceCard>}
      {!loading && !error && quiz && currentQuestion && <div className="attempt-page">
        <div className="attempt-header">
          <div>
            <p className="eyebrow">Quiz in progress</p>
            <h1>{quiz.title}</h1>
          </div>
          {remainingSeconds !== null && (
            <div className={`timer${remainingSeconds < 60 ? ' timer-warning' : ''}`} aria-live="polite">
              <span>Time left</span>
              <strong>{formatCountdown(remainingSeconds)}</strong>
            </div>
          )}
        </div>
        <div className="attempt-progress-bar" aria-label={`Progress: ${answeredCount} of ${questions.length} questions answered`}>
          <div className="attempt-progress-meta">
            <span>Progress</span>
            <strong>{answeredCount} of {questions.length} answered ({progressPercent}%)</strong>
          </div>
          <div className="attempt-progress-track" role="progressbar" aria-valuenow={answeredCount} aria-valuemin={0} aria-valuemax={questions.length}>
            <div className="attempt-progress-fill" style={{ width: `${progressPercent}%` }} />
          </div>
        </div>
        {submitError && <div className="form-alert page-alert" role="alert">{submitError}</div>}
        <div className="attempt-layout">
          <aside className="question-nav" aria-label="Question navigation">
            <p className="question-nav-title">Questions</p>
            <div className="question-nav-grid">
              {questions.map((question, index) => (
                <button
                  type="button"
                  key={question.id}
                  className={`${index === currentIndex ? 'is-current ' : ''}${answers[question.id] ? 'is-answered' : ''}`}
                  aria-label={`Go to question ${index + 1}${answers[question.id] ? ', answered' : ', unanswered'}`}
                  onClick={() => goToQuestion(index)}
                >
                  {index + 1}
                </button>
              ))}
            </div>
            <p className="question-progress">{answeredCount} of {questions.length} answered</p>
          </aside>
          <SurfaceCard className="question-card">
            <div className="question-card-header">
              <p className="question-number">Question {currentIndex + 1} of {questions.length}</p>
            </div>
            <h2>{currentQuestion.question_text}</h2>
            <div className="option-list">
              {currentQuestion.options.map((option) => (
                <label className={`option-choice${answers[currentQuestion.id] === option.id ? ' is-selected' : ''}`} key={option.id}>
                  <input type="radio" name={`question-${currentQuestion.id}`} checked={answers[currentQuestion.id] === option.id} disabled={submitting || timeExpired} onChange={() => chooseAnswer(option.id)} />
                  <span>{option.option_text}</span>
                </label>
              ))}
            </div>
            {confirmingSubmit && (
              <div className="submit-confirm-panel" role="region" aria-label="Confirm quiz submission">
                <p className="submit-confirm-title">Submit your quiz answers?</p>
                <p className="submit-confirm-copy">You have answered {answeredCount} of {questions.length} questions. You cannot change your answers after submission.</p>
                <div className="submit-confirm-actions">
                  <button className="button button-primary" type="button" disabled={submitting} onClick={confirmSubmit}>
                    {submitting ? 'Submitting…' : 'Confirm Submission'}
                  </button>
                  <button className="button button-secondary" type="button" disabled={submitting} onClick={() => setConfirmingSubmit(false)}>
                    Cancel
                  </button>
                </div>
              </div>
            )}
            <div className="attempt-actions">
              <button className="button button-quiet" type="button" disabled={currentIndex === 0 || submitting} onClick={() => goToQuestion(currentIndex - 1)}>Previous</button>
              {currentIndex < questions.length - 1 ? (
                <button className="button button-primary" type="button" onClick={() => goToQuestion(currentIndex + 1)}>Next</button>
              ) : (
                <button className="button button-primary submit-quiz-button" type="button" disabled={submitting || confirmingSubmit || timeExpired} onClick={openSubmitConfirmation}>
                  {submitting ? 'Submitting…' : 'Submit quiz'}
                </button>
              )}
            </div>
          </SurfaceCard>
        </div>
      </div>}
    </DashboardLayout>
  )
}

export default QuizAttemptPage
