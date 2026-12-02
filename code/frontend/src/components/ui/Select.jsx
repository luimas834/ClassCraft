// A drop-down list of fixed choices, with the same label and error frame as
// Input. The options are given as {value, label} so a screen passes data, not
// markup.

import Field from './Field.jsx'
import { inputClasses } from './Input.jsx'
import { cn } from '../../lib/cn.js'

export default function Select({
  id,
  label,
  options,
  required = false,
  hint,
  error,
  placeholder,
  className,
  ...rest
}) {
  return (
    <Field id={id} label={label} required={required} hint={hint} error={error}>
      {({ hintId, errorId }) => (
        <select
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
}
