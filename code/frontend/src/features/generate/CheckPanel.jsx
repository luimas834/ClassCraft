// Step 1 of SCR-20: run the data tests and list what came out.
//
// Findings are grouped by how serious they are, and each one carries the
// button that opens the place to put it right.

import { AlertTriangle, Check, Info } from 'lucide-react'
import { Link } from 'react-router-dom'

import Button from '../../components/ui/Button.jsx'

const LEVELS = [
  { level: 'error', title: 'Errors', icon: AlertTriangle, tone: 'text-danger' },
  { level: 'warning', title: 'Warnings', icon: AlertTriangle, tone: 'text-warning' },
  { level: 'info', title: 'Notes', icon: Info, tone: 'text-info' },
]

/** "No errors · 2 warnings", the line beside the Check data button. */
export function summaryLine(result) {
  if (!result) {
    return 'Not checked yet'
  }
  const errors = result.errors ? `${result.errors} errors` : 'No errors'
  return `${errors} · ${result.warnings} warnings`
}

export default function CheckPanel({ result, running, onRun }) {
  return (
    <section className="rounded-control border border-border bg-surface p-3">
      <div className="flex flex-wrap items-center gap-3">
        <h2 className="text-section font-semibold text-text">1 Check data</h2>

        <span className="flex items-center gap-1 text-body text-muted">
          {result && !result.errors && <Check size={16} className="text-success" aria-hidden="true" />}
          {summaryLine(result)}
        </span>

        <div className="ml-auto">
          <Button onClick={onRun} loading={running} loadingLabel="Checking…">
            Check data
          </Button>
        </div>
      </div>

      {result &&
        LEVELS.map(({ level, title, icon: Icon, tone }) => {
          const items = (result.items ?? []).filter((item) => item.level === level)
          if (items.length === 0) {
            return null
          }
          return (
            <div key={level} className="mt-3">
              <h3 className="text-body font-medium text-text">{title}</h3>
              <ul className="mt-1 space-y-1">
                {items.map((item) => (
                  <li
                    key={`${item.code}-${item.sentence}`}
                    className="flex flex-wrap items-center gap-2 text-body"
                  >
                    <Icon size={16} className={tone} aria-hidden="true" />
                    <span className="min-w-0 flex-1">{item.sentence}</span>
                    {item.fix && (
                      <Link
                        to={item.fix.route}
                        className="shrink-0 text-body text-brand-700 hover:underline"
                      >
                        Fix
                      </Link>
                    )}
                  </li>
                ))}
              </ul>
            </div>
          )
        })}
    </section>
  )
}
