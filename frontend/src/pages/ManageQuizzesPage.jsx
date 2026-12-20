import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import DashboardLayout from '../components/DashboardLayout'
import { BackLink, EmptyState, ErrorState, FormField, LoadingState, PageHeader, SurfaceCard } from '../components/ui'
import { useAuth } from '../hooks/useAuth'
import { api } from '../services/api'

const initialForm = { title: '', description: '', category_id: '', difficulty: 'easy', time_limit_seconds: '' }

function formatTime(seconds) {
  if (!seconds) return 'No time limit'
  return `${Math.round(seconds / 60)} min`
}

function formFromQuiz(quiz) {
  return {
    title: quiz.title || '',
    description: quiz.description || '',
    category_id: String(quiz.category?.id || quiz.category_id || ''),
    difficulty: quiz.difficulty || 'easy',
    time_limit_seconds: quiz.time_limit_seconds ? String(quiz.time_limit_seconds) : '',
  }
}

function ManageQuizzesPage() {
  const navigate = useNavigate()
  const { accessToken, signOut } = useAuth()
  const [quizzes, setQuizzes] = useState([])
  const [categories, setCategories] = useState([])
  const [form, setForm] = useState(initialForm)
  const [editingQuiz, setEditingQuiz] = useState(null)
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [deletingId, setDeletingId] = useState(null)
  const [publicationAction, setPublicationAction] = useState(null)
  const [error, setError] = useState('')
  const [actionError, setActionError] = useState('')
  const [formError, setFormError] = useState('')
  const [fieldErrors, setFieldErrors] = useState({})
  const [success, setSuccess] = useState('')
  const [retryKey, setRetryKey] = useState(0)

  useEffect(() => {
    let cancelled = false
    async function loadManagementData() {
      setLoading(true)
      setError('')
      try {
        const [quizData, categoryData] = await Promise.all([
          api.get('/quizzes/admin', { headers: { Authorization: `Bearer ${accessToken}` } }),
          api.get('/categories'),
        ])
        if (!cancelled) {
          setQuizzes(quizData)
          setCategories(categoryData)
        }
      } catch (requestError) {
        if (!cancelled) {
          if (requestError.status === 401 || requestError.status === 403) signOut()
          else setError(requestError.message)
        }
      } finally {
        if (!cancelled) setLoading(false)
      }
    }
    loadManagementData()
    return () => { cancelled = true }
  }, [accessToken, retryKey, signOut])

  const updateField = (event) => {
    const { name, value } = event.target
    setForm((current) => ({ ...current, [name]: value }))
    setFieldErrors((current) => ({ ...current, [name]: '' }))
    setFormError('')
    setSuccess('')
  }

  const validate = () => {
    const nextErrors = {}
    if (!form.title.trim()) nextErrors.title = 'Quiz title is required.'
    if (!form.category_id) nextErrors.category_id = 'Select a category.'
    if (!form.difficulty) nextErrors.difficulty = 'Select a difficulty.'
    if (form.time_limit_seconds && Number(form.time_limit_seconds) <= 0) nextErrors.time_limit_seconds = 'Time limit must be greater than zero.'
    return nextErrors
  }

  const resetForm = () => {
    setForm(initialForm)
    setEditingQuiz(null)
    setFieldErrors({})
    setFormError('')
  }

  const handleEdit = (quiz) => {
    setEditingQuiz(quiz)
    setForm(formFromQuiz(quiz))
    setFieldErrors({})
    setFormError('')
    setSuccess('')
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  const handleSubmit = async (event) => {
    event.preventDefault()
    const validationErrors = validate()
    setFieldErrors(validationErrors)
    setFormError('')
    setSuccess('')
    if (Object.keys(validationErrors).length) return
    setSubmitting(true)
    const payload = {
      category_id: Number(form.category_id),
      title: form.title.trim(),
      description: form.description.trim() || null,
      difficulty: form.difficulty,
      time_limit_seconds: form.time_limit_seconds ? Number(form.time_limit_seconds) : null,
    }
    try {
      if (editingQuiz) {
        await api.put(`/quizzes/${editingQuiz.id}`, payload, { headers: { Authorization: `Bearer ${accessToken}` } })
        setSuccess('Quiz updated successfully. Its publication status was preserved.')
      } else {
        await api.post('/quizzes', payload, { headers: { Authorization: `Bearer ${accessToken}` } })
        setSuccess('Quiz created as a draft.')
      }
      resetForm()
      setRetryKey((key) => key + 1)
    } catch (requestError) {
      if (requestError.status === 401 || requestError.status === 403) signOut()
      else setFormError(requestError.message)
    } finally {
      setSubmitting(false)
    }
  }

  const handleDelete = async (quiz) => {
    if (!window.confirm(`Delete “${quiz.title}”? This cannot be undone.`)) return
    setDeletingId(quiz.id)
    setError('')
    setSuccess('')
    try {
      await api.delete(`/quizzes/${quiz.id}`, { headers: { Authorization: `Bearer ${accessToken}` } })
      if (editingQuiz?.id === quiz.id) resetForm()
      setSuccess('Quiz deleted successfully.')
      setRetryKey((key) => key + 1)
    } catch (requestError) {
      if (requestError.status === 401 || requestError.status === 403) signOut()
      else setError(requestError.message)
    } finally {
      setDeletingId(null)
    }
  }

  const handlePublicationChange = async (quiz) => {
    const publishing = quiz.publication_status === 'draft'
    const action = publishing ? 'publish' : 'unpublish'
    const confirmation = publishing
      ? `Publish “${quiz.title}”? It will become visible to quiz takers.`
      : `Unpublish “${quiz.title}”? It will be hidden from quiz takers.`
    if (!window.confirm(confirmation)) return

    setPublicationAction(quiz.id)
    setActionError('')
    setSuccess('')
    try {
      await api.post(`/quizzes/${quiz.id}/${action}`, {}, {
        headers: { Authorization: `Bearer ${accessToken}` },
      })
      setQuizzes((current) => current.map((item) => item.id === quiz.id
        ? { ...item, publication_status: publishing ? 'published' : 'draft' }
        : item))
      setSuccess(`Quiz ${publishing ? 'published' : 'unpublished'} successfully.`)
      setRetryKey((key) => key + 1)
    } catch (requestError) {
      if (requestError.status === 401 || requestError.status === 403) signOut()
      else setActionError(requestError.message)
    } finally {
      setPublicationAction(null)
    }
  }

  return (
    <DashboardLayout>
      <div className="manage-quizzes-page">
        <BackLink to="/admin" label="← Back to Admin Dashboard" />
        <PageHeader eyebrow="Administration" title="Manage quizzes" description="Create, edit, and review the quiz library." />
        {loading && <SurfaceCard><LoadingState /></SurfaceCard>}
        {!loading && error && <SurfaceCard><ErrorState message={error} /><button className="button button-primary retry-button" type="button" onClick={() => setRetryKey((key) => key + 1)}>Try again</button></SurfaceCard>}
        {!loading && !error && <>
          {success && <div className="form-success page-alert" role="status">{success}</div>}
          {actionError && <div className="form-alert page-alert" role="alert">{actionError}</div>}
          <section className="quiz-management-grid">
            <SurfaceCard className="quiz-form-card">
              <p className="eyebrow">{editingQuiz ? 'Edit quiz' : 'New quiz'}</p>
              <h2>{editingQuiz ? 'Update quiz details' : 'Create a quiz'}</h2>
              <form className="quiz-form" noValidate onSubmit={handleSubmit}>
                <FormField id="title" label="Title" value={form.title} onChange={updateField} error={fieldErrors.title} placeholder="Quiz title" disabled={submitting} />
                <div className="form-field"><label htmlFor="description">Description <span className="optional-label">(optional)</span></label><textarea id="description" name="description" value={form.description} onChange={updateField} rows="4" placeholder="What will learners explore?" disabled={submitting} /></div>
                <div className="form-field"><label htmlFor="category_id">Category</label><select id="category_id" name="category_id" value={form.category_id} onChange={updateField} disabled={submitting} aria-invalid={Boolean(fieldErrors.category_id)}><option value="">Select a category</option>{categories.map((category) => <option key={category.id} value={category.id}>{category.name}</option>)}</select>{fieldErrors.category_id && <p className="field-error">{fieldErrors.category_id}</p>}</div>
                <div className="quiz-form-row"><div className="form-field"><label htmlFor="difficulty">Difficulty</label><select id="difficulty" name="difficulty" value={form.difficulty} onChange={updateField} disabled={submitting}><option value="easy">Easy</option><option value="medium">Medium</option><option value="hard">Hard</option></select></div><FormField id="time_limit_seconds" label="Time limit (seconds)" type="number" min="1" value={form.time_limit_seconds} onChange={updateField} error={fieldErrors.time_limit_seconds} placeholder="Optional" disabled={submitting} /></div>
                {formError && <div className="form-alert" role="alert">{formError}</div>}
                <div className="form-actions"><button className="button button-primary form-submit" type="submit" disabled={submitting}>{submitting ? 'Saving…' : editingQuiz ? 'Save changes' : 'Create draft quiz'}</button>{editingQuiz && <button className="button button-secondary" type="button" onClick={resetForm} disabled={submitting}>Cancel</button>}</div>
              </form>
            </SurfaceCard>
            <SurfaceCard className="quiz-admin-list-card">
              <div className="section-heading"><div><p className="eyebrow">Quiz library</p><h2>All quizzes</h2></div><span className="category-count">{quizzes.length}</span></div>
              {quizzes.length === 0 ? <EmptyState title="No quizzes yet" description="Create a draft quiz using the form." /> : <div className="managed-quiz-list">{quizzes.map((quiz) => <div className="managed-quiz" key={quiz.id}><div className="managed-quiz-heading"><strong>{quiz.title}</strong><em className={`status-pill status-${quiz.publication_status}`}>{quiz.publication_status}</em></div><small>{quiz.category?.name || 'Uncategorized'} · {quiz.difficulty} · {formatTime(quiz.time_limit_seconds)}</small>{quiz.description && <p>{quiz.description}</p>}<div className="managed-quiz-actions"><button className="button button-secondary" type="button" onClick={() => navigate(`/admin/quizzes/${quiz.id}/questions`)} disabled={submitting || deletingId !== null || publicationAction !== null}>Questions</button><button className="button button-secondary" type="button" onClick={() => handleEdit(quiz)} disabled={submitting || deletingId !== null || publicationAction !== null}>Edit</button><button className={`button ${quiz.publication_status === 'draft' ? 'button-primary' : 'button-secondary'}`} type="button" onClick={() => handlePublicationChange(quiz)} disabled={submitting || deletingId !== null || publicationAction !== null}>{publicationAction === quiz.id ? 'Saving…' : quiz.publication_status === 'draft' ? 'Publish' : 'Unpublish'}</button><button className="button button-danger" type="button" onClick={() => handleDelete(quiz)} disabled={submitting || deletingId === quiz.id || publicationAction !== null}>{deletingId === quiz.id ? 'Deleting…' : 'Delete'}</button></div></div>)}</div>}
            </SurfaceCard>
          </section>
        </>}
      </div>
    </DashboardLayout>
  )
}

export default ManageQuizzesPage
