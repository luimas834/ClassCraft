// Step 4 of SCR-18: what was saved, and where to go next.

import { Check } from 'lucide-react'
import { useNavigate } from 'react-router-dom'

import Button from '../../components/ui/Button.jsx'

/** "Imported 226 rows: 58 teachers, 31 rooms, …" */
export function savedLine(report) {
  const saved = report.saved ?? {}
  const total = Object.values(saved).reduce((sum, count) => sum + count, 0)
  const parts = Object.entries(saved)
    .filter(([, count]) => count > 0)
    .map(([name, count]) => `${count} ${name.toLowerCase()}`)

  return parts.length
    ? `Imported ${total} rows: ${parts.join(', ')}`
    : 'Nothing was imported.'
}

export default function DoneStep({ report, onStartAgain }) {
  const navigate = useNavigate()

  return (
    <div>
      <p className="flex items-center gap-2 text-section font-medium text-success">
        <Check size={20} aria-hidden="true" />
        {savedLine(report)}
      </p>

      <div className="mt-4 flex flex-wrap gap-2">
        <Button variant="primary" onClick={() => navigate('/app/data/lessons')}>
          Go to lessons
        </Button>
        <Button onClick={() => navigate('/app/generate')}>Check data</Button>
        <Button onClick={onStartAgain}>Import another file</Button>
      </div>
    </div>
  )
}
