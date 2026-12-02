// A drop-down list of fixed choices, with the same label and error frame as
// Input. The options are given as {value, label} so a screen passes data, not
// markup.

import { forwardRef } from 'react'

import Field from './Field.jsx'
import { inputClasses } from './Input.jsx'
import { cn } from '../../lib/cn.js'

// Like Input, this passes the ref through so React Hook Form can read the
// chosen value.
const Select = forwardRef(function Select(
  { id, label, options, required = false, hint, error, placeholder, className, ...rest },
  ref,
) {
  return (
    <Field id={id} label={label} required={required} hint={hint} error={error}>
      {({ hintId, errorId }) => (
        <select
          ref={ref}
          id={id}
          required={required}
          aria-invalid={error ? 'true' : undefined}
          aria-describedby={errorId ?? hintId}
          className={cn(inputClasses, error ? 'border-danger' : 'border-border', className)}
          {...rest}
        >
          {placeholder && <option value="">{placeholder}</option>}
          {options.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>
      )}
    </Field>
  )
})

export default Select
