// SCR-18 Import: four steps from a spreadsheet to saved data.
//
// Source, file, preview, done. The file is kept in memory between step 2 and
// step 3, because the same file is sent twice: once to be checked and once to
// be saved. A wrong import is hard to undo, so nothing is saved until the
// committee has seen the preview and pressed Import.

import { useState } from 'react'

import DoneStep from './DoneStep.jsx'
import FileStep from './FileStep.jsx'
import PreviewStep from './PreviewStep.jsx'
import SourceStep from './SourceStep.jsx'
import { useImportFile } from '../../api/imports.js'
import ConfirmDialog from '../../components/ui/ConfirmDialog.jsx'
import PageHeader from '../../components/ui/PageHeader.jsx'
import { notify } from '../../components/ui/Toaster.jsx'
import { cn } from '../../lib/cn.js'

const STEPS = [
  { number: 1, title: 'Source' },
  { number: 2, title: 'File' },
  { number: 3, title: 'Preview' },
  { number: 4, title: 'Done' },
]

export const LEAVE_QUESTION = 'Leave without importing?'

export default function ImportPage() {
  const [step, setStep] = useState(1)
  const [source, setSource] = useState(null)
  const [file, setFile] = useState(null)
  const [entity, setEntity] = useState('teachers')
  const [report, setReport] = useState(null)
  const [fileProblem, setFileProblem] = useState(null)
  const [leaving, setLeaving] = useState(null)

  const send = useImportFile()

  async function run(dryRun) {
    setFileProblem(null)
    try {
      const answer = await send.mutateAsync({ file, dryRun, source, entity })
      setReport(answer)
      setStep(dryRun ? 3 : 4)
      if (!dryRun) {
        const saved = Object.values(answer.saved ?? {}).reduce((sum, count) => sum + count, 0)
        notify.done(`Imported ${saved} rows`)
      }
    } catch (problem) {
      // A file the server could not read is shown on step 2, where the file
      // was chosen, rather than as a toast that disappears.
      setFileProblem(problem.message)
      setStep(2)
    }
  }

  function startAgain() {
    setStep(1)
    setSource(null)
    setFile(null)
    setReport(null)
    setFileProblem(null)
  }

  // Part 7.8: leaving the preview without importing asks first.
  function tryToGoBack(to) {
    if (step === 3) {
      setLeaving(to)
      return
    }
    setStep(to)
  }

  return (
    <div>
      <PageHeader title="Import data" />

      <ol className="mb-4 flex flex-wrap items-center gap-2 text-body">
        {STEPS.map((one) => (
          <li
            key={one.number}
            aria-current={one.number === step ? 'step' : undefined}
            className={cn(
              'rounded-control px-2 py-1',
              one.number === step ? 'bg-brand-50 font-medium text-brand-700' : 'text-muted',
            )}
          >
            {one.number} {one.title}
          </li>
        ))}
      </ol>

      {step === 1 && (
        <SourceStep source={source} onChoose={setSource} onNext={() => setStep(2)} />
      )}

      {step === 2 && (
        <FileStep
          source={source}
          file={file}
          entity={entity}
          onFile={setFile}
          onEntity={setEntity}
          onBack={() => setStep(1)}
          onCheck={() => run(true)}
          checking={send.isPending}
          serverProblem={fileProblem}
        />
      )}

      {step === 3 && report && (
        <PreviewStep
          report={report}
          onBack={() => tryToGoBack(2)}
          onImport={() => run(false)}
          importing={send.isPending}
        />
      )}

      {step === 4 && report && <DoneStep report={report} onStartAgain={startAgain} />}

      {leaving !== null && (
        <ConfirmDialog
          open
          onClose={() => setLeaving(null)}
          onConfirm={() => {
            setStep(leaving)
            setLeaving(null)
          }}
          title={LEAVE_QUESTION}
          body="Nothing of this file has been saved yet."
          confirmLabel="Leave"
        />
      )}
    </div>
  )
}
