import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { BackLink, EmptyState, ErrorState, LoadingState, PageHeader, SurfaceCard } from '../components/ui'
import { api } from '../services/api'

function formatTime(seconds) {
  if (!seconds) return 'No time limit'
  const minutes = Math.round(seconds / 60)
  return `${minutes} min${minutes === 1 ? '' : 's'}`
}

function QuizCard({ quiz }) {
  return (
    <SurfaceCard className="quiz-card">
      <div className="quiz-card-topline"><span className="category-badge">{quiz.category?.name || 'Uncategorized'}</span><span className="difficulty-badge">{quiz.difficulty}</span></div>
      <h2>{quiz.title}</h2>
      <p className="quiz-description">{quiz.description || 'No description provided.'}</p>
      <div className="quiz-card-meta"><span aria-label={`Time limit: ${formatTime(quiz.time_limit_seconds)}`}>◷ {formatTime(quiz.time_limit_seconds)}</span></div>
      <Link className="button button-primary quiz-start-button" to={`/quiz/${quiz.id}/attempt`}>Start quiz <span aria-hidden="true">→</span></Link>
    </SurfaceCard>
  )
}

function QuizBrowsingPage() {
  const [quizzes, setQuizzes] = useState([])
  const [categories, setCategories] = useState([])
  const [search, setSearch] = useState('')
  const [categoryId, setCategoryId] = useState('all')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [refreshKey, setRefreshKey] = useState(0)

  useEffect(() => {
    let cancelled = false

    async function loadQuizLibrary() {
      setLoading(true)
      setError('')
      try {
        const [quizList, categoryList] = await Promise.all([
          api.get('/quizzes'),
          api.get('/categories'),
        ])
        const quizDetails = await Promise.all(quizList.map((quiz) => api.get(`/quizzes/${quiz.id}`)))
        if (!cancelled) {
          setQuizzes(quizList.map((quiz, index) => ({ ...quiz, description: quizDetails[index].description })))
          setCategories(categoryList)
        }
      } catch (requestError) {
        if (!cancelled) setError(requestError.message)
      } finally {
        if (!cancelled) setLoading(false)
      }
    }

    loadQuizLibrary()
    return () => { cancelled = true }
  }, [refreshKey])

  const filteredQuizzes = useMemo(() => {
    const titleSearch = search.trim().toLowerCase()
    return quizzes.filter((quiz) => {
      const matchesTitle = !titleSearch || quiz.title.toLowerCase().includes(titleSearch)
      const matchesCategory = categoryId === 'all' || quiz.category?.id === Number(categoryId)
      return matchesTitle && matchesCategory
    })
  }, [categoryId, quizzes, search])

  const hasActiveFilters = search !== '' || categoryId !== 'all'
  const resetFilters = () => {
    setSearch('')
    setCategoryId('all')
  }

  return (
    <div className="quiz-library-page">
      <BackLink to="/dashboard" className="quiz-library-back" />
      <PageHeader eyebrow="Quiz library" title="Find your next challenge" description="Explore published quizzes and choose a topic that interests you." />
      <SurfaceCard className="quiz-filters">
        <div className="filter-field"><label htmlFor="quiz-search">Search quizzes</label><input id="quiz-search" type="search" value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search by title" /></div>
        <div className="filter-field"><label htmlFor="quiz-category">Filter by category</label><select id="quiz-category" value={categoryId} onChange={(event) => setCategoryId(event.target.value)}><option value="all">All categories</option>{categories.map((category) => <option value={category.id} key={category.id}>{category.name}</option>)}</select></div>
      </SurfaceCard>
      {!loading && !error && (
        <div className="quiz-results-bar">
          <p className="quiz-results-count">
            {hasActiveFilters
              ? <>Showing <strong>{filteredQuizzes.length}</strong> of {quizzes.length} {quizzes.length === 1 ? 'quiz' : 'quizzes'}</>
              : <><strong>{quizzes.length}</strong> {quizzes.length === 1 ? 'quiz' : 'quizzes'} available</>}
          </p>
          {hasActiveFilters && (
            <button className="button button-quiet quiz-reset-button" type="button" onClick={resetFilters}>Reset Filters</button>
          )}
        </div>
      )}
      {loading && <SurfaceCard><LoadingState /></SurfaceCard>}
      {!loading && error && <SurfaceCard><ErrorState message={error} /><button className="button button-primary retry-button" type="button" onClick={() => setRefreshKey((key) => key + 1)}>Try again</button></SurfaceCard>}
      {!loading && !error && filteredQuizzes.length === 0 && <SurfaceCard><EmptyState title={quizzes.length ? 'No matching quizzes' : 'No published quizzes yet'} description={quizzes.length ? 'Try a different title or category.' : 'Published quizzes will appear here when they are ready.'} /></SurfaceCard>}
      {!loading && !error && filteredQuizzes.length > 0 && <div className="quiz-card-grid">{filteredQuizzes.map((quiz) => <QuizCard key={quiz.id} quiz={quiz} />)}</div>}
    </div>
  )
}

export default QuizBrowsingPage
