// SCR-03 Change password.
//
// Reached in two ways: forced, right after a first sign-in with a temporary
// password, or chosen later from the user menu. Forced means there is no way
// out but signing out, so Cancel is hidden.

import { useQueryClient } from '@tanstack/react-query'
import { useForm } from 'react-hook-form'
import { useNavigate } from 'react-router-dom'

import { changePassword } from '../../api/auth.js'
import { ME_KEY, homeFor, useAuth } from '../../auth/AuthProvider.jsx'
import UserMenu from '../../components/layout/UserMenu.jsx'
import Button from '../../components/ui/Button.jsx'
import Input from '../../components/ui/Input.jsx'
import { notify } from '../../components/ui/Toaster.jsx'

const SHORTEST = 10

export default function ChangePasswordPage() {
  const { user, signOut } = useAuth()
  const navigate = useNavigate()
  const queryClient = useQueryClient()

  const forced = Boolean(user && user.must_change_password)

  const {
    register,
    handleSubmit,
    watch,
    setError,
    formState: { errors, isSubmitting, isValid },
  } = useForm({
    mode: 'onBlur',
    defaultValues: { currentPassword: '', newPassword: '', repeatPassword: '' },
  })

  const newPassword = watch('newPassword')

  async function onSubmit(values) {
    try {
      await changePassword(values)
      // The password is new, so the forced flag is gone: ask again who we are.
      await queryClient.invalidateQueries({ queryKey: ME_KEY })
      notify.done('Password changed')
      navigate(homeFor(user), { replace: true })
    } catch (error) {
      // The server checks the current password and the reuse rule, and names
      // the field it refused (Part 3.2), so the message lands under that box.
      const fields = error.fields ?? {}
      if (fields.current_password) {
        setError('currentPassword', { message: fields.current_password })
      }
      if (fields.new_password) {
        setError('newPassword', { message: fields.new_password })
      }
      if (!fields.current_password && !fields.new_password) {
        setError('currentPassword', { message: error.message })
      }
    }
  }

  return (
    <div className="min-h-screen bg-page">
      {/* While the change is forced this bar is the only way out, through
          Sign out in the user menu. */}
      <header className="flex h-14 items-center gap-4 border-b border-border bg-surface px-4">
        <span className="text-section font-semibold text-brand-700">ClassCraft</span>
        <div className="ml-auto">
          <UserMenu user={user} onSignOut={signOut} />
        </div>
      </header>

      <div className="mx-auto max-w-md p-4 lg:p-6">
      <h1 className="mb-1 text-title font-semibold text-text">Change password</h1>
      {forced && (
        <p className="mb-4 rounded-control bg-warning-bg px-3 py-2 text-body text-warning">
          You are using a temporary password. Choose your own to continue.
        </p>
      )}

      <form
        onSubmit={handleSubmit(onSubmit)}
        className="flex flex-col gap-3 rounded-control border border-border bg-surface p-4"
        noValidate
      >
        <Input
          id="current-password"
          label="Current password"
          type="password"
          autoComplete="current-password"
          error={errors.currentPassword && errors.currentPassword.message}
          {...register('currentPassword', { required: 'Enter your current password.' })}
        />

        <Input
          id="new-password"
          label="New password"
          type="password"
          autoComplete="new-password"
          hint="At least 10 characters."
          error={errors.newPassword && errors.newPassword.message}
          {...register('newPassword', {
            required: 'Use at least 10 characters.',
            minLength: { value: SHORTEST, message: 'Use at least 10 characters.' },
          })}
        />

        <Input
          id="repeat-password"
          label="Repeat new password"
          type="password"
          autoComplete="new-password"
          error={errors.repeatPassword && errors.repeatPassword.message}
          {...register('repeatPassword', {
            required: 'The two passwords do not match.',
            validate: (value) =>
              value === newPassword || 'The two passwords do not match.',
          })}
        />

        <div className="mt-1 flex justify-end gap-2">
          {/* Hidden while the change is forced: there is nothing to go back to. */}
          {!forced && (
            <Button variant="secondary" onClick={() => navigate(-1)}>
              Cancel
            </Button>
          )}
          <Button
            type="submit"
            variant="primary"
            disabled={!isValid}
            loading={isSubmitting}
            loadingLabel="Changing…"
          >
            Change password
          </Button>
        </div>
      </form>
      </div>
    </div>
  )
}
