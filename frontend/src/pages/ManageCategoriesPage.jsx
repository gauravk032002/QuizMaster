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
  const [listMessage, setListMessage] = useState('')
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')
  const [retryKey, setRetryKey] = useState(0)

  const [editingCategory, setEditingCategory] = useState(null)
  const [editForm, setEditForm] = useState({ name: '', description: '' })
  const [editFieldError, setEditFieldError] = useState('')
  const [editFormError, setEditFormError] = useState('')
  const [savingEdit, setSavingEdit] = useState(false)

  const [deletingCategory, setDeletingCategory] = useState(null)
  const [deleteError, setDeleteError] = useState('')
  const [deleting, setDeleting] = useState(false)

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

  useEffect(() => {
    if (!editingCategory && !deletingCategory) return undefined
    const handleKeyDown = (event) => {
      if (event.key !== 'Escape') return
      if (editingCategory && !savingEdit) {
        setEditingCategory(null)
      } else if (deletingCategory && !deleting) {
        setDeletingCategory(null)
      }
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [editingCategory, savingEdit, deletingCategory, deleting])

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
    setListMessage('')
    try {
      await api.post(
        '/categories',
        { name, description: form.description.trim() || null },
        { headers: { Authorization: `Bearer ${accessToken}` } },
      )
      setForm({ name: '', description: '' })
      setSuccess('Category created successfully.')
      setRetryKey((key) => key + 1)
    } catch (requestError) {
      if (requestError.status === 401 || requestError.status === 403) {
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

  const openEditModal = (category) => {
    setEditingCategory(category)
    setEditForm({ name: category.name || '', description: category.description || '' })
    setEditFieldError('')
    setEditFormError('')
    setListMessage('')
  }

  const closeEditModal = () => {
    if (savingEdit) return
    setEditingCategory(null)
    setEditFieldError('')
    setEditFormError('')
  }

  const updateEditField = (event) => {
    const { name, value } = event.target
    setEditForm((current) => ({ ...current, [name]: value }))
    setEditFieldError('')
    setEditFormError('')
  }

  const handleEditSubmit = async (event) => {
    event.preventDefault()
    if (!editingCategory) return
    const name = editForm.name.trim()
    if (!name) {
      setEditFieldError('Category name is required.')
      return
    }
    const hasDuplicate = categories.some(
      (item) => item.id !== editingCategory.id && item.name.trim() === name,
    )
    if (hasDuplicate) {
      setEditFormError('A category with this name already exists.')
      return
    }

    setSavingEdit(true)
    setEditFieldError('')
    setEditFormError('')
    try {
      const updated = await api.put(
        `/categories/${editingCategory.id}`,
        { name, description: editForm.description.trim() || null },
        { headers: { Authorization: `Bearer ${accessToken}` } },
      )
      setCategories((current) =>
        current.map((item) => (item.id === updated.id ? updated : item)),
      )
      setEditingCategory(null)
      setListMessage('Category updated successfully.')
    } catch (requestError) {
      if (requestError.status === 401 || requestError.status === 403) {
        signOut()
      } else if (requestError.status === 409) {
        setEditFormError('A category with this name already exists.')
      } else {
        setEditFormError(requestError.message)
      }
    } finally {
      setSavingEdit(false)
    }
  }

  const openDeleteModal = (category) => {
    setDeletingCategory(category)
    setDeleteError('')
    setListMessage('')
  }

  const closeDeleteModal = () => {
    if (deleting) return
    setDeletingCategory(null)
    setDeleteError('')
  }

  const handleDeleteConfirm = async () => {
    if (!deletingCategory) return
    setDeleting(true)
    setDeleteError('')
    try {
      await api.delete(`/categories/${deletingCategory.id}`, {
        headers: { Authorization: `Bearer ${accessToken}` },
      })
      setCategories((current) =>
        current.filter((item) => item.id !== deletingCategory.id),
      )
      setDeletingCategory(null)
      setListMessage('Category deleted successfully.')
    } catch (requestError) {
      if (requestError.status === 401 || requestError.status === 403) {
        signOut()
      } else {
        setDeleteError(requestError.message)
      }
    } finally {
      setDeleting(false)
    }
  }

  return (
    <DashboardLayout>
      <div className="manage-categories-page">
        <BackLink to="/admin" label="← Back to Admin Dashboard" />
        <PageHeader eyebrow="Administration" title="Manage categories" description="Create, update, and organize the categories that help learners discover quizzes." />
        <section className="category-management-grid">
          <SurfaceCard className="category-form-card">
            <p className="eyebrow">New category</p>
            <h2>Create a category</h2>
            <form className="category-form" noValidate onSubmit={handleSubmit}>
              <FormField
                id="name"
                label="Category name"
                value={form.name}
                onChange={updateField}
                error={fieldError}
                placeholder="e.g. Science"
                disabled={submitting}
              />
              <div className="form-field">
                <label htmlFor="description">
                  Description <span className="optional-label">(optional)</span>
                </label>
                <textarea
                  id="description"
                  name="description"
                  value={form.description}
                  onChange={updateField}
                  placeholder="What kind of quizzes belong here?"
                  rows="4"
                  disabled={submitting}
                />
              </div>
              {formError && <div className="form-alert" role="alert">{formError}</div>}
              {success && <div className="form-success" role="status">{success}</div>}
              <button className="button button-primary form-submit" type="submit" disabled={submitting}>
                {submitting ? 'Creating…' : 'Create category'}
              </button>
            </form>
          </SurfaceCard>

          <SurfaceCard className="category-list-card">
            <div className="section-heading">
              <div>
                <p className="eyebrow">Library structure</p>
                <h2>All categories</h2>
              </div>
              <span className="category-count">{categories.length}</span>
            </div>
            {listMessage && <div className="form-success category-list-status" role="status">{listMessage}</div>}
            {loading && <LoadingState />}
            {!loading && error && (
              <>
                <ErrorState message={error} />
                <button className="button button-primary retry-button" type="button" onClick={() => setRetryKey((key) => key + 1)}>
                  Try again
                </button>
              </>
            )}
            {!loading && !error && categories.length === 0 && (
              <EmptyState title="No categories yet" description="Create the first category using the form." />
            )}
            {!loading && !error && categories.length > 0 && (
              <div className="managed-category-list">
                {categories.map((category) => (
                  <div className="managed-category" key={category.id}>
                    <div className="managed-category-header">
                      <span className="admin-category-mark" aria-hidden="true">#</span>
                      <div className="managed-category-content">
                        <strong>{category.name}</strong>
                        <small>{category.description || 'No description provided.'}</small>
                      </div>
                    </div>
                    <div className="managed-category-actions">
                      <button
                        className="button button-secondary"
                        type="button"
                        onClick={() => openEditModal(category)}
                        disabled={submitting || savingEdit || deleting}
                      >
                        Edit
                      </button>
                      <button
                        className="button button-danger"
                        type="button"
                        onClick={() => openDeleteModal(category)}
                        disabled={submitting || savingEdit || deleting}
                      >
                        {deleting && deletingCategory?.id === category.id ? 'Deleting…' : 'Delete'}
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </SurfaceCard>
        </section>

        {editingCategory && (
          <div className="modal-backdrop" role="presentation" onClick={closeEditModal}>
            <div
              className="modal-dialog surface-card"
              role="dialog"
              aria-modal="true"
              aria-labelledby="edit-category-title"
              onClick={(event) => event.stopPropagation()}
            >
              <div className="modal-header">
                <div>
                  <p className="eyebrow">Edit category</p>
                  <h2 id="edit-category-title">Update category</h2>
                </div>
                <button
                  className="modal-close"
                  type="button"
                  onClick={closeEditModal}
                  aria-label="Close edit dialog"
                  disabled={savingEdit}
                >
                  ×
                </button>
              </div>
              <form className="category-form" noValidate onSubmit={handleEditSubmit}>
                <FormField
                  id="edit-category-name"
                  name="name"
                  label="Category name"
                  value={editForm.name}
                  onChange={updateEditField}
                  error={editFieldError}
                  placeholder="e.g. Science"
                  disabled={savingEdit}
                />
                <div className="form-field">
                  <label htmlFor="edit-category-description">
                    Description <span className="optional-label">(optional)</span>
                  </label>
                  <textarea
                    id="edit-category-description"
                    name="description"
                    value={editForm.description}
                    onChange={updateEditField}
                    placeholder="What kind of quizzes belong here?"
                    rows="4"
                    disabled={savingEdit}
                  />
                </div>
                {editFormError && <div className="form-alert" role="alert">{editFormError}</div>}
                <div className="modal-actions">
                  <button
                    className="button button-secondary"
                    type="button"
                    onClick={closeEditModal}
                    disabled={savingEdit}
                  >
                    Cancel
                  </button>
                  <button className="button button-primary" type="submit" disabled={savingEdit}>
                    {savingEdit ? 'Saving…' : 'Save changes'}
                  </button>
                </div>
              </form>
            </div>
          </div>
        )}

        {deletingCategory && (
          <div className="modal-backdrop" role="presentation" onClick={closeDeleteModal}>
            <div
              className="modal-dialog surface-card"
              role="dialog"
              aria-modal="true"
              aria-labelledby="delete-category-title"
              onClick={(event) => event.stopPropagation()}
            >
              <div className="modal-header">
                <div>
                  <p className="eyebrow">Confirm deletion</p>
                  <h2 id="delete-category-title">Delete category?</h2>
                </div>
                <button
                  className="modal-close"
                  type="button"
                  onClick={closeDeleteModal}
                  aria-label="Close delete dialog"
                  disabled={deleting}
                >
                  ×
                </button>
              </div>
              <p className="modal-body-text">
                Are you sure you want to delete <strong>{deletingCategory.name}</strong>? This action cannot be undone.
              </p>
              {deleteError && <div className="form-alert" role="alert">{deleteError}</div>}
              <div className="modal-actions">
                <button
                  className="button button-secondary"
                  type="button"
                  onClick={closeDeleteModal}
                  disabled={deleting}
                >
                  Cancel
                </button>
                <button
                  className="button button-danger"
                  type="button"
                  onClick={handleDeleteConfirm}
                  disabled={deleting}
                >
                  {deleting ? 'Deleting…' : 'Delete category'}
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </DashboardLayout>
  )
}

export default ManageCategoriesPage
