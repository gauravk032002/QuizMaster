import { useState } from 'react'
import { Link } from 'react-router-dom'
import AuthShell from '../components/AuthShell'
import { FormField } from '../components/ui'
import { api } from '../services/api'
import { getApiErrorState } from '../utils/authErrors'

const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

function RegisterPage() {
  const [form, setForm] = useState({ name: '', email: '', password: '', confirmPassword: '' })
  const [errors, setErrors] = useState({})
  const [formError, setFormError] = useState('')
  const [success, setSuccess] = useState(false)
  const [loading, setLoading] = useState(false)

  const updateField = (event) => {
    const { name, value } = event.target
    setForm((current) => ({ ...current, [name]: value }))
    setErrors((current) => ({ ...current, [name]: '' }))
    setFormError('')
    setSuccess(false)
  }

  const validate = () => {
    const nextErrors = {}
    if (!form.name.trim()) nextErrors.name = 'Name is required.'
    if (!form.email.trim()) nextErrors.email = 'Email is required.'
    else if (!emailPattern.test(form.email.trim())) nextErrors.email = 'Enter a valid email address.'
    if (!form.password) nextErrors.password = 'Password is required.'
    else if (form.password.length < 8) nextErrors.password = 'Password must be at least 8 characters.'
    if (!form.confirmPassword) nextErrors.confirmPassword = 'Please confirm your password.'
    else if (form.password !== form.confirmPassword) nextErrors.confirmPassword = 'Passwords do not match.'
    return nextErrors
  }

  const handleSubmit = async (event) => {
    event.preventDefault()
    const validationErrors = validate()
    setErrors(validationErrors)
    setFormError('')
    setSuccess(false)
    if (Object.keys(validationErrors).length) return

    setLoading(true)
    try {
      await api.post('/auth/register', {
        name: form.name.trim(),
        email: form.email.trim(),
        password: form.password,
      })
      setSuccess(true)
      setForm({ name: '', email: '', password: '', confirmPassword: '' })
    } catch (error) {
      const apiError = getApiErrorState(error)
      setErrors(apiError.fieldErrors)
      setFormError(apiError.formError)
    } finally {
      setLoading(false)
    }
  }

  return (
    <AuthShell eyebrow="Authentication" title="Create your account" description="Set up your QuizMaster account and make learning a habit." footerText="Already have an account?" footerLink="/login" footerLabel="Log in">
      <form className="auth-form" noValidate onSubmit={handleSubmit}>
        {formError && <div className="form-alert" role="alert">{formError}</div>}
        {success && <div className="form-success" role="status">Account created successfully. <Link to="/login">Continue to login</Link>.</div>}
        <FormField id="name" label="Full name" value={form.name} onChange={updateField} error={errors.name} autoComplete="name" placeholder="Your name" disabled={loading} />
        <FormField id="email" label="Email address" type="email" value={form.email} onChange={updateField} error={errors.email} autoComplete="email" placeholder="you@example.com" disabled={loading} />
        <FormField id="password" label="Password" type="password" value={form.password} onChange={updateField} error={errors.password} autoComplete="new-password" placeholder="At least 8 characters" disabled={loading} />
        <FormField id="confirmPassword" label="Confirm password" type="password" value={form.confirmPassword} onChange={updateField} error={errors.confirmPassword} autoComplete="new-password" placeholder="Repeat your password" disabled={loading} />
        <button className="button button-primary form-submit" type="submit" disabled={loading}>{loading ? 'Creating account…' : 'Create account'}</button>
      </form>
    </AuthShell>
  )
}

export default RegisterPage
