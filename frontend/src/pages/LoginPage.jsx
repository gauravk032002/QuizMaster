import { useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import AuthShell from '../components/AuthShell'
import { FormField } from '../components/ui'
import { useAuth } from '../hooks/useAuth'
import { api } from '../services/api'
import { getApiErrorState } from '../utils/authErrors'

const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

function LoginPage() {
  const navigate = useNavigate()
  const location = useLocation()
  const { signIn } = useAuth()
  const [form, setForm] = useState({ email: '', password: '' })
  const [errors, setErrors] = useState({})
  const [formError, setFormError] = useState('')
  const [loading, setLoading] = useState(false)

  const updateField = (event) => {
    const { name, value } = event.target
    setForm((current) => ({ ...current, [name]: value }))
    setErrors((current) => ({ ...current, [name]: '' }))
    setFormError('')
  }

  const validate = () => {
    const nextErrors = {}
    if (!form.email.trim()) nextErrors.email = 'Email is required.'
    else if (!emailPattern.test(form.email.trim())) nextErrors.email = 'Enter a valid email address.'
    if (!form.password) nextErrors.password = 'Password is required.'
    else if (form.password.length < 8) nextErrors.password = 'Password must be at least 8 characters.'
    return nextErrors
  }

  const handleSubmit = async (event) => {
    event.preventDefault()
    const validationErrors = validate()
    setErrors(validationErrors)
    setFormError('')
    if (Object.keys(validationErrors).length) return

    setLoading(true)
    try {
      const tokenResponse = await api.post('/auth/login', {
        email: form.email.trim(),
        password: form.password,
      })
      const profile = await api.get('/users/me', {
        headers: { Authorization: `Bearer ${tokenResponse.access_token}` },
      })
      signIn(tokenResponse, profile)
      const destination = location.state?.from
        ? `${location.state.from.pathname}${location.state.from.search || ''}${location.state.from.hash || ''}`
        : '/dashboard'
      navigate(destination, { replace: true })
    } catch (error) {
      const apiError = getApiErrorState(error)
      setErrors(apiError.fieldErrors)
      setFormError(apiError.formError)
    } finally {
      setLoading(false)
    }
  }

  return (
    <AuthShell eyebrow="Authentication" title="Welcome back" description="Sign in when you are ready to continue learning." footerText="New to QuizMaster?" footerLink="/register" footerLabel="Create an account">
      <form className="auth-form" noValidate onSubmit={handleSubmit}>
        {formError && <div className="form-alert" role="alert">{formError}</div>}
        <FormField id="email" label="Email address" type="email" value={form.email} onChange={updateField} error={errors.email} autoComplete="email" placeholder="you@example.com" disabled={loading} />
        <FormField id="password" label="Password" type="password" value={form.password} onChange={updateField} error={errors.password} autoComplete="current-password" placeholder="Enter your password" disabled={loading} />
        <button className="button button-primary form-submit" type="submit" disabled={loading}>{loading ? 'Signing in…' : 'Log in'}</button>
      </form>
    </AuthShell>
  )
}

export default LoginPage
