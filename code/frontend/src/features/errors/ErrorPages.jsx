// The three pages of SCR-04: an address that does not exist, a page the role
// may not see, and a crash.
//
// Each one has an icon, a title, one sentence and exactly one button, because
// Part 7 rule 3 says a screen is never a dead end.

import { AlertTriangle, HelpCircle, Lock } from 'lucide-react'
import { Link } from 'react-router-dom'

import { homeFor, useAuth } from '../../auth/AuthProvider.jsx'
import Button from '../../components/ui/Button.jsx'
import { labels } from '../../lib/labels.js'

function ErrorPage({ icon: Icon, title, sentence, action }) {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-3 bg-page p-6 text-center">
      <Icon size={32} className="text-muted" aria-hidden="true" />
      <h1 className="text-title font-semibold text-text">{title}</h1>
      <p className="max-w-md text-body text-muted">{sentence}</p>
      <div className="mt-2">{action}</div>
    </div>
  )
}

export function NotFoundPage() {
  const { user } = useAuth()

  // A visitor is sent to the routine; someone signed in goes to their own page.
  const target = user ? homeFor(user) : '/'
  const label = user ? 'Go to the dashboard' : 'Go to the routine'

  return (
    <ErrorPage
      icon={HelpCircle}
      title="Page not found"
      sentence="The page you are looking for does not exist."
      action={
        <Link to={target}>
          <Button variant="primary">{label}</Button>
        </Link>
      }
    />
  )
}

export function NoAccessPage({ sentence = 'This page is for the routine committee.' }) {
  const { user } = useAuth()

  return (
    <ErrorPage
      icon={Lock}
      title="You do not have access to this page"
      sentence={sentence}
      action={
        <Link to={user ? homeFor(user) : '/login'}>
          <Button variant="primary">Go to my page</Button>
        </Link>
      }
    />
  )
}

export function SomethingWentWrongPage() {
  return (
    <ErrorPage
      icon={AlertTriangle}
      title="Something went wrong"
      sentence={`Please try again. If it keeps happening, tell the routine committee of ${labels.departmentShort}.`}
      action={
        <Button variant="primary" onClick={() => window.location.reload()}>
          Reload the page
        </Button>
      }
    />
  )
}
