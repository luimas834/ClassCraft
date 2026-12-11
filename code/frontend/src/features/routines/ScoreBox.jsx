import { useState } from 'react'

const TITLES = {
  S1: 'Students have few idle gaps',
  S2: 'Teachers teach at preferred times',
  S3: 'Classes are spread over the week',
  S4: 'Teachers do not teach too long in a row',
}

export default function ScoreBox({ score, detail }) {
  const [open, setOpen] = useState(false)
  if (score === null || score === undefined) return null

  return (
    <div className="relative">
      <button
        type="button"
        className="rounded-control border border-border bg-surface px-2 py-1 text-small text-text hover:bg-page"
        onClick={() => setOpen((value) => !value)}
        aria-expanded={open}
      >
        Score {score}
      </button>
      {open && (
        <div className="absolute right-0 top-full z-30 mt-1 w-72 rounded-control border border-border bg-surface p-3 shadow-lg">
          <h2 className="mb-2 text-body font-semibold">Score breakdown</h2>
          {Object.entries(detail ?? {}).map(([code, values]) => (
            <p key={code} className="py-1 text-small">
              {TITLES[code] ?? code}: {values.penalty} × {values.weight} = {values.penalty * values.weight}
            </p>
          ))}
          <p className="mt-2 border-t border-border pt-2 text-small font-medium">Lower is better.</p>
        </div>
      )}
    </div>
  )
}

