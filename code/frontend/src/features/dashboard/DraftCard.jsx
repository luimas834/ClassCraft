// The newest draft, with the two numbers that decide whether it can go out.

import { useNavigate } from 'react-router-dom'

import Button from '../../components/ui/Button.jsx'

export default function DraftCard({ draft }) {
  const navigate = useNavigate()

  return (
    <section className="rounded-control border border-border bg-surface p-3">
      <h2 className="text-section font-semibold text-text">Latest draft</h2>

      {draft ? (
        <>
          <p className="mt-1 text-body font-medium text-text">
            {draft.name}
            {draft.score !== null && draft.score !== undefined ? ` · score ${draft.score}` : ''}
          </p>
          <p className="text-detail text-muted">
            {draft.problems} problems · {draft.unplaced} unplaced
          </p>
          <div className="mt-2">
            <Button onClick={() => navigate(`/app/routines/${draft.id}`)}>Open</Button>
          </div>
        </>
      ) : (
        <p className="mt-1 text-body text-muted">No draft yet.</p>
      )}
    </section>
  )
}
