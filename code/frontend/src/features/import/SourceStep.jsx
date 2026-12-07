// Step 1 of SCR-18: which kind of file is being brought in.

import { Download } from 'lucide-react'

import { TEMPLATE_ADDRESS } from '../../api/imports.js'
import Button from '../../components/ui/Button.jsx'
import { cn } from '../../lib/cn.js'

export const SOURCES = [
  {
    value: 'excel',
    title: 'Excel workbook',
    hint: 'recommended',
    ready: true,
  },
  {
    value: 'csv',
    title: 'CSV files',
    hint: 'one file per kind of data',
    ready: true,
  },
  {
    value: 'asc',
    title: 'aSc TimeTables XML',
    hint: 'File > Export > aSc Timetables 2012 XML',
    ready: false,
  },
]

export default function SourceStep({ source, onChoose, onNext }) {
  return (
    <div>
      <div className="grid gap-3 sm:grid-cols-3">
        {SOURCES.map((one) => (
          <div
            key={one.value}
            className={cn(
              'rounded-control border p-3',
              one.value === source ? 'border-brand-600 bg-brand-50' : 'border-border bg-surface',
              !one.ready && 'opacity-60',
            )}
          >
            <button
              type="button"
              disabled={!one.ready}
              onClick={() => onChoose(one.value)}
              aria-pressed={one.value === source}
              className="w-full text-left disabled:cursor-not-allowed"
            >
              <span className="block text-body font-semibold text-text">{one.title}</span>
              <span className="block text-detail text-muted">{one.hint}</span>
              {!one.ready && <span className="mt-1 block text-detail text-muted">Available soon</span>}
            </button>

            {one.value === 'excel' && (
              <a
                href={TEMPLATE_ADDRESS}
                className="mt-2 inline-flex items-center gap-1 text-body text-brand-700 hover:underline"
              >
                <Download size={16} aria-hidden="true" />
                Download template
              </a>
            )}
          </div>
        ))}
      </div>

      <div className="mt-4 flex justify-end">
        <Button variant="primary" disabled={!source} onClick={onNext}>
          Next
        </Button>
      </div>
    </div>
  )
}
