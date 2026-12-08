// Making an account for every teacher at once (SCR-27).
//
// Two steps in one dialog: a question with the count, and then the result.
// The result holds one temporary password per teacher, which is the one time
// anybody sees them, so the committee can take them away as a CSV file. The
// file is built here in the browser from what the server just answered; the
// passwords are never requested a second time and never stored.

import Button from '../../components/ui/Button.jsx'
import Dialog from '../../components/ui/Dialog.jsx'
import Table from '../../components/ui/Table.jsx'

const COLUMNS = [
  { key: 'full_name', title: 'Name' },
  { key: 'email', title: 'Email' },
  {
    key: 'temporary_password',
    title: 'Temporary password',
    render: (row) => <code className="tabular">{row.temporary_password}</code>,
  },
]

// A CSV field is quoted and any quote inside it is doubled, so a name with a
// comma in it does not split into two columns.
function csvField(value) {
  return `"${String(value ?? '').replace(/"/g, '""')}"`
}

function csvFor(created) {
  const header = ['Name', 'Email', 'Temporary password'].map(csvField).join(',')
  const rows = created.map((row) =>
    [row.full_name, row.email, row.temporary_password].map(csvField).join(','),
  )
  return [header, ...rows].join('\r\n')
}

export default function BulkAccountsDialog({
  open,
  onClose,
  eligibleCount,
  result,
  onConfirm,
  running,
}) {
  function download() {
    const file = new Blob([csvFor(result.created)], { type: 'text/csv;charset=utf-8' })
    const url = URL.createObjectURL(file)
    const link = document.createElement('a')
    link.href = url
    link.download = 'classcraft-teacher-accounts.csv'
    document.body.append(link)
    link.click()
    link.remove()
    URL.revokeObjectURL(url)
  }

  if (!result) {
    return (
      <Dialog
        open={open}
        onClose={onClose}
        title="Create accounts for all teachers"
        width="small"
        footer={
          <>
            <Button variant="secondary" onClick={onClose}>
              Cancel
            </Button>
            <Button variant="primary" onClick={onConfirm} loading={running} loadingLabel="Creating…">
              Create accounts
            </Button>
          </>
        }
      >
        <p className="text-body text-text">
          Create accounts for {eligibleCount} teachers who have an email address and no account?
        </p>
      </Dialog>
    )
  }

  return (
    <Dialog
      open={open}
      onClose={onClose}
      title={`Created ${result.created.length} accounts`}
      width="large"
      footer={
        <>
          <Button
            variant="secondary"
            onClick={download}
            disabled={result.created.length === 0}
          >
            Download as CSV
          </Button>
          <Button variant="primary" onClick={onClose}>
            Done
          </Button>
        </>
      }
    >
      <div className="flex flex-col gap-3">
        <p className="text-small text-muted">
          Each password is shown only once. Download the file or copy the passwords now.
        </p>

        <Table caption="New accounts" columns={COLUMNS} rows={result.created} />

        {result.skipped.length > 0 && (
          <p className="text-small text-muted">
            Skipped: {result.skipped.length} teachers without an email address.
          </p>
        )}
      </div>
    </Dialog>
  )
}
