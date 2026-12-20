import { useEffect, useState } from 'react'
import DashboardLayout from '../components/DashboardLayout'
import { BackLink, EmptyState, ErrorState, FormField, LoadingState, PageHeader, SurfaceCard } from '../components/ui'
import { useAuth } from '../hooks/useAuth'
import { api } from '../services/api'

function ManageCategoriesPage() {
  const { accessToken, signOut } = useAuth()
  const [categories, setCategories] = useState([])
  const [form, setForm] = useState({ name: '', description: '' })
  const [fieldError, setFieldError] = useState('')
  const [formError, setFormError] = useState('')
  const [success, setSuccess] = useState('')
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')
  const [retryKey, setRetryKey] = useState(0)

  useEffect(() => {
    let cancelled = false
    async function loadCategories() {
      setLoading(true)
      setError('')
      try {
        const data = await api.get('/categories')
        if (!cancelled) setCategories(data)
      } catch (requestError) {
        if (!cancelled) {
          if (requestError.status === 401) signOut()
          else setError(requestError.message)
        }
      } finally {
        if (!cancelled) setLoading(false)
      }
    }
    loadCategories()
    return () => { cancelled = true }
  }, [retryKey, signOut])

  const updateField = (event) => {
    const { name, value } = event.target
    setForm((current) => ({ ...current, [name]: value }))
    setFieldError('')
    setFormError('')
    setSuccess('')
  }

  const handleSubmit = async (event) => {
    event.preventDefault()
    const name = form.name.trim()
    if (!name) {
      setFieldError('Category name is required.')
      return
    }
    setSubmitting(true)
    setFieldError('')
    setFormError('')
    setSuccess('')
    try {
      await api.post('/categories', { name, description: form.description.trim() || null }, { headers: { Authorization: `Bearer ${accessToken}` } })
      setForm({ name: '', description: '' })
      setSuccess('Category created successfully.')
      setRetryKey((key) => key + 1)
    } catch (requestError) {
      if (requestError.status === 401) {
        signOut()
      } else if (requestError.status === 409) {
        setFormError('A category with this name already exists.')
      } else {
        setFormError(requestError.message)
      }
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <DashboardLayout>
      <div className="manage-categories-page">
        <BackLink to="/admin" label="← Back to Admin Dashboard" />
        <PageHeader eyebrow="Administration" title="Manage categories" description="Create the categories that help learners discover quizzes." />
        <section className="category-management-grid">
          <SurfaceCard className="category-form-card"><p className="eyebrow">New category</p><h2>Create a category</h2><form className="category-form" noValidate onSubmit={handleSubmit}><FormField id="name" label="Category name" value={form.name} onChange={updateField} error={fieldError} placeholder="e.g. Science" disabled={submitting} /><div className="form-field"><label htmlFor="description">Description <span className="optional-label">(optional)</span></label><textarea id="description" name="description" value={form.description} onChange={updateField} placeholder="What kind of quizzes belong here?" rows="4" disabled={submitting} /></div>{formError && <div className="form-alert" role="alert">{formError}</div>}{success && <div className="form-success" role="status">{success}</div>}<button className="button button-primary form-submit" type="submit" disabled={submitting}>{submitting ? 'Creating…' : 'Create category'}</button></form></SurfaceCard>
          <SurfaceCard className="category-list-card"><div className="section-heading"><div><p className="eyebrow">Library structure</p><h2>All categories</h2></div><span className="category-count">{categories.length}</span></div>{loading && <LoadingState />}{!loading && error && <><ErrorState message={error} /><button className="button button-primary retry-button" type="button" onClick={() => setRetryKey((key) => key + 1)}>Try again</button></>}{!loading && !error && categories.length === 0 && <EmptyState title="No categories yet" description="Create the first category using the form." />}{!loading && !error && categories.length > 0 && <div className="managed-category-list">{categories.map((category) => <div className="managed-category" key={category.id}><span className="admin-category-mark" aria-hidden="true">#</span><div><strong>{category.name}</strong><small>{category.description || 'No description provided.'}</small></div></div>)}</div>}</SurfaceCard>
        </section>
      </div>
    </DashboardLayout>
  )
}

export default ManageCategoriesPage
