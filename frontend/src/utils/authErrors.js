export function getApiErrorState(error) {
  const fieldErrors = {}
  const details = error?.details?.detail

  if (Array.isArray(details)) {
    details.forEach((item) => {
      const field = item.loc?.at(-1)
      if (field && typeof field === 'string') fieldErrors[field] = item.msg
    })
  }

  if (error?.status === 0) return { fieldErrors, formError: error.message }
  if (error?.status === 401) return { fieldErrors, formError: 'Invalid email or password.' }
  if (error?.status === 409) return { fieldErrors: { email: error.message }, formError: '' }
  return { fieldErrors, formError: error?.message || 'The request could not be completed.' }
}
