// Step 2 of SCR-18: choose the file and ask the server to check it.
//
// Nothing is saved here. "Check file" sends the file as a dry run, which is
// what fills the preview of step 3.

import { Upload } from 'lucide-react'
import { useRef, useState } from 'react'

import Button from '../../components/ui/Button.jsx'
import Select from '../../components/ui/Select.jsx'

// Part 6.7 refuses anything bigger, so the browser says so first.
const MOST_BYTES = 5 * 1024 * 1024

export const TOO_BIG = 'The file is larger than 5 MB.'
export const WRONG_KIND = 'Choose an .xlsx file for a workbook, or a .csv file for one kind of data.'

const CSV_KINDS = [
  { value: 'teachers', label: 'Teachers' },
  { value: 'rooms', label: 'Rooms' },
  { value: 'classes', label: 'Classes' },
  { value: 'groups', label: 'Groups' },
  { value: 'courses', label: 'Courses' },
  { value: 'lessons', label: 'Lessons' },
]

/** Is this the kind of file the chosen source expects? */
export function looksRight(file, source) {
  const name = (file?.name ?? '').toLowerCase()
  return source === 'csv' ? name.endsWith('.csv') : name.endsWith('.xlsx')
}

export default function FileStep({
  source,
  file,
  entity,
  onFile,
  onEntity,
  onBack,
  onCheck,
  checking,
  serverProblem,
}) {
  const picker = useRef(null)
  const [problem, setProblem] = useState(null)

  function take(chosen) {
    if (!chosen) {
      return
    }
    if (!looksRight(chosen, source)) {
      setProblem(WRONG_KIND)
      return
    }
    if (chosen.size > MOST_BYTES) {
      setProblem(TOO_BIG)
      return
    }
    setProblem(null)
    onFile(chosen)
  }

  return (
    <div>
      <div
        onDragOver={(event) => event.preventDefault()}
        onDrop={(event) => {
          event.preventDefault()
          take(event.dataTransfer.files[0])
        }}
        className="flex flex-col items-center gap-2 rounded-control border border-dashed border-border
                   bg-surface px-4 py-10 text-center"
      >
        <Upload size={24} className="text-muted" aria-hidden="true" />
        <p className="text-body text-muted">Drop the file here, or</p>
        <Button onClick={() => picker.current?.click()}>Choose a file</Button>
        <input
          ref={picker}
          type="file"
          accept={source === 'csv' ? '.csv' : '.xlsx'}
          aria-label="Choose a file"
          className="sr-only"
          onChange={(event) => take(event.target.files[0])}
        />
        {file && <p className="text-body text-text">{file.name}</p>}
      </div>

      {source === 'csv' && (
        <div className="mt-3 max-w-xs">
          <Select
            id="csv-entity"
            label="This file contains"
            value={entity}
            options={CSV_KINDS}
            onChange={(event) => onEntity(event.target.value)}
          />
        </div>
      )}

      {(problem || serverProblem) && (
        <p className="mt-3 rounded-control border border-danger-bg bg-danger-bg px-3 py-2 text-body text-danger">
          {problem ?? serverProblem}
        </p>
      )}

      <div className="mt-4 flex justify-end gap-2">
        <Button onClick={onBack}>Back</Button>
        <Button
          variant="primary"
          disabled={!file}
          loading={checking}
          loadingLabel="Checking…"
          onClick={onCheck}
        >
          Check file
        </Button>
      </div>
    </div>
  )
}
