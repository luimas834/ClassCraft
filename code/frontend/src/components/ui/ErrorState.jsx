// What a screen shows when a request failed.
// It names the thing that could not be loaded and offers one button that tries
// the same request again.

import { AlertTriangle } from 'lucide-react'

import Button from './Button.jsx'

export default function ErrorState({ message, onRetry, retryLabel = 'Try again' }) {
  return (
    <div className="flex flex-col items-center gap-3 px-4 py-12 text-center">
      <AlertTriangle size={32} className="text-danger" aria-hidden="true" />
      <p className="text-section font-medium text-text">{message}</p>
      {onRetry && (
        <Button variant="secondary" onClick={onRetry}>
          {retryLabel}
        </Button>
      )}
    </div>
  )
}
