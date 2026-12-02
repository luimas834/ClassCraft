// SCR-02 Sign in.
//
// The only page where someone types a password. The answer sets an httpOnly
// cookie, which JavaScript cannot read, so nothing is kept in the browser here.

import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'

import { homeFor, useAuth } from '../../auth/AuthProvider.jsx'
import Button from '../../components/ui/Button.jsx'
import Input from '../../components/ui/Input.jsx'
import { labels } from '../../lib/labels.js'

// Enough to catch a typed mistake; the server decides what really exists.
const EMAIL_SHAPE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

export default function SignInPage() {
  const { user, signIn } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [failure, setFailure] = useState(null)

  // Set by the guard or by a session that ended, so sign-in can come back.
  const from = location.state && location.state.from
  const notice = location.state && location.state.notice

  const {
    register,
    handleSubmit,
    watch,
    formState: { errors, isSubmitting },
  } = useForm({ mode: 'onBlur', defaultValues: { email: '', password: '' } })

  const email = watch('email')
  const password = watch('password')

  // Someone who is already signed in has nothing to do here.
  if (user) {
    return <Navigate to={homeFor(user)} replace />
  }

  async function onSubmit(values) {
    setFailure(null)
    try {
      const signedIn = await signIn(values)
      if (signedIn.must_change_password) {
        navigate('/account/password', { replace: true })
        return
      }
      navigate(from ?? homeFor(signedIn), { replace: true })
    } catch (error) {
      // The backend writes these sentences itself (Part 6.2), so they are
      // shown as they arrive instead of being guessed from the code.
      setFailure(error.message)
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-page p-4">
      <div className="w-full max-w-sm rounded-control border border-border bg-surface p-6">
        <p className="text-title font-semibold text-brand-700">ClassCraft</p>
        <h1 className="mb-1 text-section font-semibold text-text">Sign in for staff</h1>
        <p className="mb-4 text-detail text-muted">
          {labels.department} · {labels.semester}
        </p>

        {notice && (
          <p className="mb-4 rounded-control bg-info-bg px-3 py-2 text-body text-info">{notice}</p>
        )}

        <form onSubmit={handleSubmit(onSubmit)} className="flex flex-col gap-3" noValidate>
          <Input
            id="email"
            label="Email"
            type="email"
            autoComplete="email"
            error={errors.email && errors.email.message}
            {...register('email', {
              required: 'Enter your email address.',
              pattern: { value: EMAIL_SHAPE, message: 'This does not look like an email address.' },
            })}
          />

          <Input
            id="password"
            label="Password"
            type="password"
            autoComplete="current-password"
            error={errors.password && errors.password.message}
            {...register('password', { required: 'Enter your password.' })}
          />

          {failure && (
            <p role="alert" className="rounded-control bg-danger-bg px-3 py-2 text-body text-danger">
              {failure}
            </p>
          )}

          <Button
            type="submit"
            variant="primary"
            fullWidth
            // Part 7.5: nothing to send while a box is empty.
            disabled={!email || !password}
            loading={isSubmitting}
            loadingLabel="Signing in…"
          >
            Sign in
          </Button>
        </form>

        <p className="mt-4 text-detail text-muted">
          Forgot your password? Ask a routine committee member to reset it.
        </p>
        <Link to="/" className="mt-3 inline-block text-body text-brand-700 hover:underline">
          ‹ Back to the routine
        </Link>
      </div>
    </div>
  )
}
