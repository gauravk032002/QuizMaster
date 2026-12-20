import { useEffect, useRef, useState } from 'react'
import { Link, useLocation, useNavigate, useSearchParams } from 'react-router-dom'
import DashboardLayout from '../components/DashboardLayout'
import { EmptyState, ErrorState, LoadingState, SurfaceCard } from '../components/ui'
import { useAuth } from '../hooks/useAuth'
import { api } from '../services/api'

function getEncouragingMessage(percentage) {
  if (percentage === null || percentage === undefined) return ''
  const score = Number(percentage)
  if (score >= 100) return 'Congratulations! Perfect score! Excellent work!'
  if (score >= 80) return "Great job! You're doing really well!"
  if (score >= 60) return 'Good effort! Keep learning and improving!'
  if (score >= 40) return "Keep practising! You're getting there!"
  return "Don't give up! Learn from your mistakes and try again!"
}

function QuizResultPage() {
  const [searchParams] = useSearchParams()
  const attemptId = searchParams.get('attempt_id')
  const { accessToken, signOut } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [retryKey, setRetryKey] = useState(0)
  const [reviewIndex, setReviewIndex] = useState(0)
  const [visitedReviews, setVisitedReviews] = useState(() => new Set([0]))
  const summaryRef = useRef(null)

  useEffect(() => {
    let cancelled = false
    async function loadResult() {
      if (!attemptId) {
        setError('This result link is missing an attempt ID.')
        setLoading(false)
        return
      }
      setLoading(true)
      setError('')
      try {
        const data = await api.get(`/attempts/${attemptId}/result`, { headers: { Authorization: `Bearer ${accessToken}` } })
        if (!cancelled) {
          setResult(data)
          setReviewIndex(0)
          setVisitedReviews(new Set([0]))
        }
      } catch (requestError) {
        if (cancelled) return
        if (requestError.status === 401) {
          signOut()
          navigate('/login', { replace: true, state: { from: location } })
        } else if (requestError.status === 403) {
          setError('You do not have permission to view this attempt result.')
        } else if (requestError.status === 404) {
          setError('This attempt result could not be found.')
        } else {
          setError(requestError.message)
        }
      } finally {
        if (!cancelled) setLoading(false)
      }
    }
    loadResult()
    return () => { cancelled = true }
  }, [accessToken, attemptId, location, navigate, retryKey, signOut])

  const isCompleted = result?.status === 'completed'
  const percentageLabel = result?.percentage === null || result?.percentage === undefined ? '—' : `${result.percentage}%`
  const encouragingMessage = isCompleted ? getEncouragingMessage(result?.percentage) : ''
  const questionReviews = Array.isArray(result?.question_reviews) ? result.question_reviews : []
  const totalReviews = questionReviews.length
  const safeReviewIndex = totalReviews ? Math.min(reviewIndex, totalReviews - 1) : 0
  const currentReview = totalReviews ? questionReviews[safeReviewIndex] : null
  const reviewProgressPercent = totalReviews ? Math.round(((safeReviewIndex + 1) / totalReviews) * 100) : 0

  const goToReview = (nextIndex) => {
    if (!totalReviews) return
    const bounded = Math.max(0, Math.min(nextIndex, totalReviews - 1))
    setReviewIndex(bounded)
    setVisitedReviews((current) => {
      if (current.has(bounded)) return current
      const updated = new Set(current)
      updated.add(bounded)
      return updated
    })
  }

  const finishReview = () => {
    summaryRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }

  return (
    <DashboardLayout>
      {loading && <SurfaceCard><LoadingState /></SurfaceCard>}
      {!loading && error && <SurfaceCard><ErrorState message={error} /><button className="button button-primary retry-button" type="button" onClick={() => setRetryKey((key) => key + 1)}>Try again</button><div className="result-error-links"><Link to="/dashboard">Dashboard</Link><Link to="/quizzes">Browse quizzes</Link></div></SurfaceCard>}
      {!loading && !error && result && <div className="result-page">
        <div className="result-heading" ref={summaryRef}><p className="eyebrow">Quiz result</p><h1>{result.quiz_title}</h1><span className={`status-pill status-${result.status}`}>{result.status.replace('_', ' ')}</span></div>
        <SurfaceCard className="score-card">
          <div className={`score-ring${isCompleted ? '' : ' is-pending'}`} style={isCompleted ? { '--score-percentage': `${result.percentage}%` } : undefined}><div><strong>{percentageLabel}</strong><span>{isCompleted ? 'Your score' : 'Not submitted'}</span></div></div>
          <div className="score-summary">
            <p className="eyebrow">Overall score</p>
            <h2>{isCompleted ? `${result.score} / ${result.maximum_possible_score}` : 'Awaiting submission'}</h2>
            <p>{isCompleted ? 'Your result was calculated by QuizMaster.' : 'Complete and submit the attempt to see your score.'}</p>
            {encouragingMessage && <p className="score-feedback-banner" role="status">{encouragingMessage}</p>}
          </div>
        </SurfaceCard>
        <section className="result-count-grid" aria-label="Result summary">
          <SurfaceCard className="result-count-card"><span>Correct</span><strong>{isCompleted ? result.correct_answers : '—'}</strong></SurfaceCard>
          <SurfaceCard className="result-count-card"><span>Incorrect</span><strong>{isCompleted ? result.incorrect_answers : '—'}</strong></SurfaceCard>
          <SurfaceCard className="result-count-card"><span>Unanswered</span><strong>{result.unanswered_questions}</strong></SurfaceCard>
          <SurfaceCard className="result-count-card"><span>Answered</span><strong>{result.answered_questions} / {result.total_questions}</strong></SurfaceCard>
        </section>
        {!isCompleted && <SurfaceCard className="result-pending"><EmptyState title="This attempt is still in progress" description="Correctness and score details will appear after the attempt is submitted." /></SurfaceCard>}
        <div className="result-links"><Link className="button button-primary" to="/dashboard">Dashboard</Link><Link className="button button-quiet" to="/quizzes">Browse quizzes</Link><Link className="button button-quiet" to="/history">Attempt history</Link></div>
        {isCompleted && (
          <section className="answer-review-section" aria-labelledby="answer-review-heading">
            <div className="answer-review-header">
              <div>
                <p className="eyebrow">Detailed feedback</p>
                <h2 id="answer-review-heading">Review Your Answers</h2>
              </div>
              {questionReviews.length > 0 && <span className="review-total-pill">{questionReviews.length} {questionReviews.length === 1 ? 'question' : 'questions'}</span>}
            </div>
            {totalReviews === 0 ? (
              <SurfaceCard>
                <EmptyState title="No answer review available" description="Question review details were not returned for this attempt." />
              </SurfaceCard>
            ) : currentReview && (() => {
              const isUnanswered = currentReview.selected_answer_text === null || currentReview.selected_answer_text === undefined
              const statusClass = isUnanswered ? 'is-unanswered' : currentReview.is_correct ? 'is-correct' : 'is-incorrect'
              const statusLabel = isUnanswered ? 'Not answered' : currentReview.is_correct ? 'Correct' : 'Incorrect'
              const awardedPoints = currentReview.is_correct ? currentReview.points : 0
              const explanationText = currentReview.explanation && currentReview.explanation.trim()
                ? currentReview.explanation
                : 'No explanation provided for this question.'
              const isFirstReview = safeReviewIndex === 0
              const isLastReview = safeReviewIndex === totalReviews - 1

              return (
                <div className="answer-review-viewer">
                  <div className="review-progress-bar">
                    <div className="attempt-progress-meta">
                      <span>Review progress</span>
                      <strong>Question {safeReviewIndex + 1} of {totalReviews}</strong>
                    </div>
                    <div className="attempt-progress-track" role="progressbar" aria-valuenow={safeReviewIndex + 1} aria-valuemin={1} aria-valuemax={totalReviews}>
                      <div className="attempt-progress-fill" style={{ width: `${reviewProgressPercent}%` }} />
                    </div>
                  </div>
                  <div className="review-nav-panel" aria-label="Review question navigation">
                    <div className="review-nav-grid">
                      {questionReviews.map((item, index) => {
                        const isCurrent = index === safeReviewIndex
                        const isVisited = visitedReviews.has(index)
                        return (
                          <button
                            type="button"
                            key={item.question_id}
                            className={`${isCurrent ? 'is-current ' : ''}${!isCurrent && isVisited ? 'is-visited' : ''}`.trim()}
                            aria-label={`Review question ${index + 1}${isCurrent ? ', current' : isVisited ? ', reviewed' : ''}`}
                            aria-current={isCurrent ? 'step' : undefined}
                            onClick={() => goToReview(index)}
                          >
                            {index + 1}
                          </button>
                        )
                      })}
                    </div>
                  </div>
                  <SurfaceCard className={`review-card ${statusClass}`} key={currentReview.question_id}>
                    <div className="review-card-top">
                      <span className="review-question-number">Question {safeReviewIndex + 1}</span>
                      <div className="review-card-badges">
                        <span className="review-points">{awardedPoints} / {currentReview.points} {currentReview.points === 1 ? 'pt' : 'pts'}</span>
                        <span className={`review-status-badge ${statusClass}`}>{statusLabel}</span>
                      </div>
                    </div>
                    <h3 className="review-question-text">{currentReview.question_text}</h3>
                    <div className="review-answers-grid">
                      <div className={`review-answer-box ${statusClass}`}>
                        <strong>Your answer</strong>
                        <span>{isUnanswered ? 'Not answered' : currentReview.selected_answer_text}</span>
                      </div>
                      <div className="review-answer-box is-correct-reference">
                        <strong>Correct answer</strong>
                        <span>{currentReview.correct_answer_text}</span>
                      </div>
                    </div>
                    <div className="review-explanation">
                      <strong>Explanation</strong>
                      <p>{explanationText}</p>
                    </div>
                    <div className="review-actions">
                      <button className="button button-quiet" type="button" disabled={isFirstReview} onClick={() => goToReview(safeReviewIndex - 1)}>
                        Previous
                      </button>
                      {isLastReview ? (
                        <button className="button button-primary" type="button" onClick={finishReview}>
                          Finish Review
                        </button>
                      ) : (
                        <button className="button button-primary" type="button" onClick={() => goToReview(safeReviewIndex + 1)}>
                          Next
                        </button>
                      )}
                    </div>
                  </SurfaceCard>
                </div>
              )
            })()}
          </section>
        )}
      </div>}
    </DashboardLayout>
  )
}

export default QuizResultPage
