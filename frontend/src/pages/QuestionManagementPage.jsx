import { useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import DashboardLayout from '../components/DashboardLayout'
import { BackLink, EmptyState, ErrorState, FormField, LoadingState, PageHeader, SurfaceCard } from '../components/ui'
import { useAuth } from '../hooks/useAuth'
import { api } from '../services/api'

const MAX_EXPLANATION_LENGTH = 2000
const makeOption = (order) => ({ option_text: '', option_order: order })
const initialForm = { question_text: '', points: '1', question_order: '', correct_option_order: '1', explanation: '', options: [makeOption(1), makeOption(2)] }

function formFromQuestion(question) {
  const correct = question.options.find((option) => option.id === question.correct_option_id)
  return {
    question_text: question.question_text,
    points: String(question.points),
    question_order: String(question.question_order),
    correct_option_order: String(correct?.option_order || question.options[0]?.option_order || 1),
    explanation: question.explanation || '',
    options: question.options.map((option) => ({ option_text: option.option_text, option_order: option.option_order })),
  }
}

function QuestionManagementPage() {
  const { quizId } = useParams()
  const { accessToken, signOut } = useAuth()
  const [quiz, setQuiz] = useState(null)
  const [questions, setQuestions] = useState([])
  const [form, setForm] = useState(initialForm)
  const [editingQuestion, setEditingQuestion] = useState(null)
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [deletingId, setDeletingId] = useState(null)
  const [error, setError] = useState('')
  const [formError, setFormError] = useState('')
  const [success, setSuccess] = useState('')
  const [retryKey, setRetryKey] = useState(0)

  useEffect(() => {
    let cancelled = false
    async function loadData() {
      setLoading(true)
      setError('')
      try {
        const [quizData, questionData] = await Promise.all([
          api.get('/quizzes/admin', { headers: { Authorization: `Bearer ${accessToken}` } }),
          api.get(`/admin/quizzes/${quizId}/questions`, { headers: { Authorization: `Bearer ${accessToken}` } }),
        ])
        const selectedQuiz = quizData.find((item) => item.id === Number(quizId))
        if (!selectedQuiz) throw Object.assign(new Error('Quiz not found.'), { status: 404 })
        if (!cancelled) {
          setQuiz(selectedQuiz)
          setQuestions(questionData)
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
    loadData()
    return () => { cancelled = true }
  }, [accessToken, quizId, retryKey, signOut])

  const resetForm = () => {
    setForm(initialForm)
    setEditingQuestion(null)
    setFormError('')
  }

  const updateFormField = (event) => {
    const { name, value } = event.target
    setForm((current) => ({ ...current, [name]: value }))
    setFormError('')
    setSuccess('')
  }

  const updateOption = (index, value) => {
    setForm((current) => ({
      ...current,
      options: current.options.map((option, optionIndex) => optionIndex === index ? { ...option, option_text: value } : option),
    }))
    setFormError('')
  }

  const addOption = () => setForm((current) => ({ ...current, options: [...current.options, makeOption(current.options.length + 1)] }))

  const removeOption = (index) => {
    if (form.options.length <= 2) return
    setForm((current) => {
      const options = current.options.filter((_, optionIndex) => optionIndex !== index).map((option, optionIndex) => ({ ...option, option_order: optionIndex + 1 }))
      const selected = Number(current.correct_option_order)
      const nextCorrect = selected === current.options[index].option_order ? options[0].option_order : selected > current.options[index].option_order ? selected - 1 : selected
      return { ...current, options, correct_option_order: String(nextCorrect) }
    })
  }

  const validate = () => {
    if (!form.question_text.trim()) return 'Question text is required.'
    if (!form.points || Number(form.points) <= 0) return 'Question marks must be greater than zero.'
    if (!form.question_order || Number(form.question_order) <= 0) return 'Question order must be greater than zero.'
    if (form.options.length < 2) return 'At least two options are required.'
    if (form.options.some((option) => !option.option_text.trim())) return 'Every option must contain text.'
    if (!form.correct_option_order) return 'Select the correct option.'
    if (form.explanation.length > MAX_EXPLANATION_LENGTH) return `Explanation must be ${MAX_EXPLANATION_LENGTH} characters or fewer.`
    return ''
  }

  const handleSubmit = async (event) => {
    event.preventDefault()
    const validationError = validate()
    setFormError(validationError)
    setSuccess('')
    if (validationError) return
    setSubmitting(true)
    const payload = {
      question_text: form.question_text.trim(),
      points: Number(form.points),
      question_order: Number(form.question_order),
      correct_option_order: Number(form.correct_option_order),
      explanation: form.explanation.trim() || null,
      options: form.options.map((option, index) => ({ option_text: option.option_text.trim(), option_order: index + 1 })),
    }
    try {
      if (editingQuestion) await api.put(`/questions/${editingQuestion.id}`, payload, { headers: { Authorization: `Bearer ${accessToken}` } })
      else await api.post(`/quizzes/${quizId}/questions`, payload, { headers: { Authorization: `Bearer ${accessToken}` } })
      resetForm()
      setSuccess(editingQuestion ? 'Question updated successfully.' : 'Question added successfully.')
      setRetryKey((key) => key + 1)
    } catch (requestError) {
      if (requestError.status === 401 || requestError.status === 403) signOut()
      else setFormError(requestError.message)
    } finally {
      setSubmitting(false)
    }
  }

  const handleDelete = async (question) => {
    if (!window.confirm(`Delete question ${question.question_order}? This cannot be undone.`)) return
    setDeletingId(question.id)
    setError('')
    setSuccess('')
    try {
      await api.delete(`/questions/${question.id}`, { headers: { Authorization: `Bearer ${accessToken}` } })
      if (editingQuestion?.id === question.id) resetForm()
      setSuccess('Question deleted successfully.')
      setRetryKey((key) => key + 1)
    } catch (requestError) {
      if (requestError.status === 401 || requestError.status === 403) signOut()
      else setError(requestError.message)
    } finally {
      setDeletingId(null)
    }
  }

  const beginEdit = (question) => {
    setEditingQuestion(question)
    setForm(formFromQuestion(question))
    setFormError('')
    setSuccess('')
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  const locked = quiz?.publication_status === 'published'

  return (
    <DashboardLayout>
      <div className="question-management-page">
        <BackLink to="/admin" label="← Back to Admin Dashboard" />
        <PageHeader eyebrow="Administration" title={quiz ? `Questions: ${quiz.title}` : 'Question management'} description="Manage questions, options, marks, and correct answers for this quiz." />
        {loading && <SurfaceCard><LoadingState /></SurfaceCard>}
        {!loading && error && <SurfaceCard><ErrorState message={error} /><button className="button button-primary retry-button" type="button" onClick={() => setRetryKey((key) => key + 1)}>Try again</button></SurfaceCard>}
        {!loading && !error && quiz && <>
          {locked && <div className="form-alert page-alert" role="alert">This quiz is published. The backend does not allow its questions to be changed.</div>}
          {success && <div className="form-success page-alert" role="status">{success}</div>}
          <section className="question-management-grid">
            <SurfaceCard className="question-form-card">
              <p className="eyebrow">{editingQuestion ? 'Edit question' : 'New question'}</p>
              <h2>{editingQuestion ? 'Update question' : 'Add a question'}</h2>
              <form className="question-form" noValidate onSubmit={handleSubmit}>
                <div className="form-field"><label htmlFor="question_text">Question text</label><textarea id="question_text" name="question_text" value={form.question_text} onChange={updateFormField} rows="4" disabled={submitting || locked} /></div>
                <div className="quiz-form-row"><FormField id="points" label="Marks" type="number" min="1" value={form.points} onChange={updateFormField} disabled={submitting || locked} /><FormField id="question_order" label="Question order" type="number" min="1" value={form.question_order} onChange={updateFormField} disabled={submitting || locked} /></div>
                <div className="question-options-editor"><div className="section-heading"><h3>Options</h3><button className="button button-secondary" type="button" onClick={addOption} disabled={submitting || locked}>Add option</button></div>{form.options.map((option, index) => <div className="option-editor-row" key={option.option_order}><span className="option-order">{option.option_order}</span><input aria-label={`Option ${option.option_order} text`} value={option.option_text} onChange={(event) => updateOption(index, event.target.value)} disabled={submitting || locked} placeholder={`Option ${option.option_order}`} />{form.options.length > 2 && <button className="button button-danger" type="button" onClick={() => removeOption(index)} disabled={submitting || locked}>Remove</button>}</div>)}</div>
                <div className="form-field"><label htmlFor="correct_option_order">Correct option</label><select id="correct_option_order" name="correct_option_order" value={form.correct_option_order} onChange={updateFormField} disabled={submitting || locked}>{form.options.map((option) => <option key={option.option_order} value={option.option_order}>Option {option.option_order}</option>)}</select></div>
                <div className="form-field">
                  <label htmlFor="explanation">Explanation <span className="optional-label">(optional)</span></label>
                  <textarea
                    id="explanation"
                    name="explanation"
                    value={form.explanation}
                    onChange={updateFormField}
                    rows="3"
                    maxLength={MAX_EXPLANATION_LENGTH}
                    placeholder="Explain briefly why the correct answer is right..."
                    aria-describedby="explanation-helper"
                    disabled={submitting || locked}
                  />
                  <div className="field-meta-row" id="explanation-helper">
                    <span className="field-helper">Visible to users after quiz submission.</span>
                    <span className="field-counter">{form.explanation.length} / {MAX_EXPLANATION_LENGTH}</span>
                  </div>
                </div>
                {formError && <div className="form-alert" role="alert">{formError}</div>}
                {!locked && <div className="form-actions"><button className="button button-primary" type="submit" disabled={submitting}>{submitting ? 'Saving…' : editingQuestion ? 'Save changes' : 'Add question'}</button>{editingQuestion && <button className="button button-secondary" type="button" onClick={resetForm} disabled={submitting}>Cancel</button>}</div>}
              </form>
            </SurfaceCard>
            <SurfaceCard className="question-list-card"><div className="section-heading"><div><p className="eyebrow">Question bank</p><h2>All questions</h2></div><span className="category-count">{questions.length}</span></div>{questions.length === 0 ? <EmptyState title="No questions yet" description="Add the first question using the form." /> : <div className="managed-question-list">{questions.map((question) => <div className="managed-question" key={question.id}><div className="managed-question-heading"><strong>{question.question_order}. {question.question_text}</strong><span>{question.points} {question.points === 1 ? 'mark' : 'marks'}</span></div><ol>{question.options.map((option) => <li className={option.id === question.correct_option_id ? 'is-correct' : ''} key={option.id}>{option.option_text}{option.id === question.correct_option_id && <strong>Correct</strong>}</li>)}</ol>{question.explanation && <p className="managed-question-explanation"><strong>Explanation:</strong> {question.explanation}</p>}<div className="managed-quiz-actions"><button className="button button-secondary" type="button" onClick={() => beginEdit(question)} disabled={locked || submitting || deletingId !== null}>Edit</button><button className="button button-danger" type="button" onClick={() => handleDelete(question)} disabled={locked || submitting || deletingId === question.id}>{deletingId === question.id ? 'Deleting…' : 'Delete'}</button></div></div>)}</div>}</SurfaceCard>
          </section>
        </>}
      </div>
    </DashboardLayout>
  )
}

export default QuestionManagementPage
