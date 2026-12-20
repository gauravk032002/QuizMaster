import { Link } from 'react-router-dom'

export function BackLink({ to = '/dashboard', label = '← Back to Dashboard', className = 'page-back-button' }) {
  return <Link className={`button button-secondary ${className}`.trim()} to={to}>{label}</Link>
}

export function PageHeader({ eyebrow, title, description }) {
  return <header className="page-header"><p className="eyebrow">{eyebrow}</p><h1>{title}</h1><p className="page-description">{description}</p></header>
}

export function SurfaceCard({ children, className = '' }) {
  return <article className={`surface-card ${className}`.trim()}>{children}</article>
}

export function EmptyState({ title, description }) {
  return <div className="state-panel"><div className="state-mark" aria-hidden="true">✦</div><h2>{title}</h2><p>{description}</p></div>
}

export function LoadingState() {
  return <div className="state-panel"><div className="loading-spinner" aria-hidden="true" /><p>Loading…</p></div>
}

export function ErrorState({ message = 'Something went wrong.' }) {
  return <div className="state-panel state-error"><h2>Unable to load this page</h2><p>{message}</p></div>
}

export function FormField({ id, label, type = 'text', value, onChange, error, ...props }) {
  const errorId = `${id}-error`
  return (
    <div className="form-field">
      <label htmlFor={id}>{label}</label>
      <input
        id={id}
        name={id}
        type={type}
        value={value}
        onChange={onChange}
        aria-invalid={Boolean(error)}
        aria-describedby={error ? errorId : undefined}
        {...props}
      />
      {error && <p className="field-error" id={errorId}>{error}</p>}
    </div>
  )
}
