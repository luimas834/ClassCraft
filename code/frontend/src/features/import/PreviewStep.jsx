// Step 3 of SCR-18: what the file would do, row by row.
//
// The report comes from a dry run, so the committee sees exactly which rows
// are new, which would change something, and which are wrong — before a
// single row is saved.

import { useState } from 'react'

import Badge from '../../components/ui/Badge.jsx'
import Button from '../../components/ui/Button.jsx'
import Checkbox from '../../components/ui/Checkbox.jsx'
import Tabs from '../../components/ui/Tabs.jsx'

// A sheet with hundreds of rows would be unreadable and slow to draw.
export const MOST_ROWS_SHOWN = 200

export const SKIPPED_NOTE =
  'Rows with errors are skipped. Fix them in the file and import again; rows already ' +
  'imported are updated, not duplicated.'

const CHIPS = {
  new: { label: 'New', tone: 'success' },
  update: { label: 'Update', tone: 'info' },
  error: { label: 'Error', tone: 'danger' },
  skip: { label: 'Skipped', tone: 'neutral' },
}

/** "214 new · 12 will be updated · 3 with errors · 0 skipped" */
export function totalsLine(totals) {
  return (
    `${totals.new} new · ${totals.update} will be updated · ` +
    `${totals.error} with errors · ${totals.skip} skipped`
  )
}

/** A CSV of the rows that went wrong, built in the browser. */
export function errorCsv(report) {
  const lines = ['sheet,row,problem']
  report.sheets.forEach((sheet) => {
    sheet.rows
      .filter((row) => row.status === 'error')
      .forEach((row) => {
        const problems = row.errors.map((one) => one.message).join('; ')
        lines.push(`"${sheet.name}",${row.row},"${problems.replace(/"/g, '""')}"`)
      })
  })
  return lines.join('\n')
}

export default function PreviewStep({ report, onBack, onImport, importing }) {
  const withErrors = report.totals.error > 0
  const [onlyErrors, setOnlyErrors] = useState(withErrors)
  const [sheetName, setSheetName] = useState(report.sheets[0]?.name ?? '')

  const sheet = report.sheets.find((one) => one.name === sheetName) ?? report.sheets[0]
  const shown = (sheet?.rows ?? [])
    .filter((row) => (onlyErrors ? row.status === 'error' : true))
    .slice(0, MOST_ROWS_SHOWN)

  const columns = Object.keys(sheet?.rows[0]?.values ?? {})
  const valid = report.totals.new + report.totals.update

  function download() {
    const blob = new Blob([errorCsv(report)], { type: 'text/csv' })
    const address = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = address
    link.download = 'import_errors.csv'
    link.click()
    URL.revokeObjectURL(address)
  }

  return (
    <div>
      <p className="text-body text-text">{totalsLine(report.totals)}</p>

      <div className="mt-3">
        <Tabs
          label="Sheet"
          value={sheetName}
          onChange={setSheetName}
          tabs={report.sheets.map((one) => ({
            value: one.name,
            label: `${one.name} (${one.rows.length})`,
          }))}
        />
      </div>

      <div className="mt-3 flex flex-wrap items-center justify-between gap-2">
        <Checkbox
          id="only-errors"
          label="Show only rows with errors"
          checked={onlyErrors}
          disabled={!withErrors}
          onChange={(event) => setOnlyErrors(event.target.checked)}
        />
        <Button disabled={!withErrors} onClick={download}>
          Download error list
        </Button>
      </div>

      <div className="mt-2 overflow-x-auto rounded-control border border-border bg-surface">
        <table className="w-full border-collapse text-body">
          <thead>
            <tr className="border-b border-border text-left">
              <th scope="col" className="px-3 py-2 text-detail font-semibold text-muted">
                Row
              </th>
              <th scope="col" className="px-3 py-2 text-detail font-semibold text-muted">
                Status
              </th>
              {columns.map((column) => (
                <th
                  key={column}
                  scope="col"
                  className="px-3 py-2 text-detail font-semibold text-muted"
                >
                  {column}
                </th>
              ))}
              <th scope="col" className="px-3 py-2 text-detail font-semibold text-muted">
                Problem
              </th>
            </tr>
          </thead>
          <tbody>
            {shown.map((row) => {
              const chip = CHIPS[row.status] ?? CHIPS.skip
              return (
                <tr key={row.row} className="border-b border-border last:border-b-0">
                  <td className="tabular px-3 py-1.5">{row.row}</td>
                  <td className="px-3 py-1.5">
                    <Badge tone={chip.tone}>{chip.label}</Badge>
                  </td>
                  {columns.map((column) => (
                    <td key={column} className="px-3 py-1.5">
                      {row.values[column]}
                    </td>
                  ))}
                  <td className="px-3 py-1.5 text-danger">
                    {row.errors.map((one) => one.message).join(' · ')}
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>

      <p className="mt-2 text-detail text-muted">{SKIPPED_NOTE}</p>

      <div className="mt-4 flex justify-end gap-2">
        <Button onClick={onBack}>Back</Button>
        <Button
          variant="primary"
          disabled={valid === 0}
          loading={importing}
          loadingLabel="Importing…"
          onClick={onImport}
        >
          Import {valid} valid rows
        </Button>
      </div>
    </div>
  )
}
