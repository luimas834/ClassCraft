// The frame around one form input: the label, the red asterisk when the field
// is required, a hint under it, and the error message when something is wrong.
// Input, Select and the other controls all sit inside this, so every form in
// the app marks a mistake in the same place and the same colour.

export default function Field({ id, label, required, hint, error, children }) {
  // The input is tied to its message, so a screen reader reads the mistake too.
  const hintId = hint ? `${id}-hint` : undefined
  const errorId = error ? `${id}-error` : undefined

  return (
    <div className="flex flex-col gap-1">
      {label && (
        <label htmlFor={id} className="text-body font-medium text-text">
          {label}
          {required && (
            <span className="ml-0.5 text-danger" aria-hidden="true">
              *
            </span>
          )}
        </label>
      )}
      {children({ hintId, errorId })}
      {hint && !error && (
        <p id={hintId} className="text-detail text-muted">
          {hint}
        </p>
      )}
      {error && (
        <p id={errorId} className="text-detail text-danger">
          {error}
        </p>
      )}
    </div>
  )
}
