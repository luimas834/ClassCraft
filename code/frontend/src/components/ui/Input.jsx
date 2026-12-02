// A one-line text box with its label, hint and error message.
// The eye button for a password lives here too, so no screen builds its own.

import { forwardRef, useState } from 'react'
import { Eye, EyeOff } from 'lucide-react'

import Field from './Field.jsx'
import { cn } from '../../lib/cn.js'

export const inputClasses =
  'h-control w-full rounded-control border bg-surface px-3 text-body text-text ' +
  'placeholder:text-muted disabled:cursor-not-allowed disabled:bg-page'

// forwardRef matters here: React Hook Form hands every field a ref and reads
// the typed value through it. A plain function component would drop that ref
// and the form would never see what was typed.
const Input = forwardRef(function Input(
  { id, label, type = 'text', required = false, hint, error, className, ...rest },
  ref,
) {
  const [shown, setShown] = useState(false)
  const isPassword = type === 'password'

  return (
    <Field id={id} label={label} required={required} hint={hint} error={error}>
      {({ hintId, errorId }) => (
        <div className="relative">
          <input
            ref={ref}
            id={id}
            // The eye button turns the password into plain text and back.
            type={isPassword && shown ? 'text' : type}
            required={required}
            aria-invalid={error ? 'true' : undefined}
            aria-describedby={errorId ?? hintId}
            className={cn(
              inputClasses,
              error ? 'border-danger' : 'border-border',
              isPassword && 'pr-10',
              className,
            )}
            {...rest}
          />
          {isPassword && (
            <button
              type="button"
              onClick={() => setShown((was) => !was)}
              aria-label={shown ? 'Hide password' : 'Show password'}
              className="absolute right-1 top-0 flex h-control w-8 items-center justify-center
                         text-muted hover:text-text"
            >
              {shown ? <EyeOff size={16} aria-hidden="true" /> : <Eye size={16} aria-hidden="true" />}
            </button>
          )}
        </div>
      )}
    </Field>
  )
})

export default Input
