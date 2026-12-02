// Every shared component, in every state, on one page.
// It is for us, not for the committee: the route is added only in a
// development build. When a component looks wrong, this is where it is seen
// first, without clicking through a real screen.

import { useState } from 'react'
import { DoorOpen, Pencil, Plus, Trash2 } from 'lucide-react'

import Badge from '../../components/ui/Badge.jsx'
import Button from '../../components/ui/Button.jsx'
import Checkbox from '../../components/ui/Checkbox.jsx'
import ConfirmDialog from '../../components/ui/ConfirmDialog.jsx'
import Dialog from '../../components/ui/Dialog.jsx'
import EmptyState from '../../components/ui/EmptyState.jsx'
import ErrorState from '../../components/ui/ErrorState.jsx'
import IconButton from '../../components/ui/IconButton.jsx'
import Input from '../../components/ui/Input.jsx'
import PageHeader from '../../components/ui/PageHeader.jsx'
import SegmentedControl from '../../components/ui/SegmentedControl.jsx'
import Select from '../../components/ui/Select.jsx'
import Skeleton, { SkeletonRows } from '../../components/ui/Skeleton.jsx'
import Spinner from '../../components/ui/Spinner.jsx'
import Switch from '../../components/ui/Switch.jsx'
import Tabs from '../../components/ui/Tabs.jsx'
import { notify } from '../../components/ui/Toaster.jsx'
import { courseColours } from '../../lib/colours.js'

// One titled box, so the page reads as a list of parts.
function Section({ title, children }) {
  return (
    <section className="rounded-control border border-border bg-surface p-4">
      <h2 className="mb-3 text-section font-semibold text-text">{title}</h2>
      <div className="flex flex-wrap items-end gap-4">{children}</div>
    </section>
  )
}

export default function ComponentsPage() {
  const [dialogOpen, setDialogOpen] = useState(false)
  const [confirmOpen, setConfirmOpen] = useState(false)
  const [switchOn, setSwitchOn] = useState(true)
  const [view, setView] = useState('class')
  const [tab, setTab] = useState('first')

  return (
    <div className="mx-auto flex max-w-5xl flex-col gap-4 p-6">
      <PageHeader title="Components" count={18}>
        <Button variant="primary" icon={Plus}>
          Add thing
        </Button>
      </PageHeader>

      <Section title="Button">
        <Button variant="primary">Primary</Button>
        <Button variant="secondary">Secondary</Button>
        <Button variant="danger">Danger</Button>
        <Button variant="ghost">Ghost</Button>
        <Button variant="primary" icon={Plus}>
          With icon
        </Button>
        <Button variant="primary" loading loadingLabel="Saving…">
          Save
        </Button>
        <Button variant="primary" disabled>
          Disabled
        </Button>
      </Section>

      <Section title="IconButton">
        <IconButton icon={Pencil} label="Edit" />
        <IconButton icon={Trash2} label="Delete" />
        <IconButton icon={Pencil} label="Edit" disabled />
      </Section>

      <Section title="Input and Select">
        <div className="w-64">
          <Input id="demo-code" label="Code" required placeholder="AA" />
        </div>
        <div className="w-64">
          <Input id="demo-hint" label="Tag" hint="Up to 10 characters." />
        </div>
        <div className="w-64">
          <Input id="demo-error" label="Code" required error="This code is already used." />
        </div>
        <div className="w-64">
          <Input id="demo-password" label="Password" type="password" />
        </div>
        <div className="w-64">
          <Select
            id="demo-kind"
            label="Type"
            required
            placeholder="Choose a type"
            options={[
              { value: 'classroom', label: 'Classroom' },
              { value: 'lab', label: 'Lab' },
              { value: 'other', label: 'Other' },
            ]}
          />
        </div>
      </Section>

      <Section title="Checkbox, Switch and SegmentedControl">
        <Checkbox id="demo-external" label="Part-time or from another department" />
        <div className="flex items-center gap-2">
          <Switch checked={switchOn} onChange={setSwitchOn} label="A teacher may not be in two rooms at once" />
          <span className="text-body text-muted">{switchOn ? 'On' : 'Off'}</span>
        </div>
        <SegmentedControl
          label="View"
          value={view}
          onChange={setView}
          options={[
            { value: 'class', label: 'Class' },
            { value: 'teacher', label: 'Teacher' },
            { value: 'room', label: 'Room' },
          ]}
        />
      </Section>

      <Section title="Badge">
        <Badge>Neutral</Badge>
        <Badge tone="success">Active</Badge>
        <Badge tone="warning">Needs attention</Badge>
        <Badge tone="danger">Clash</Badge>
        <Badge tone="info">External</Badge>
      </Section>

      <Section title="Spinner and Skeleton">
        <Spinner />
        <Skeleton className="h-3 w-40" />
        <div className="w-full">
          <SkeletonRows rows={3} columns={4} />
        </div>
      </Section>

      <Section title="Tabs">
        <div className="w-full">
          <Tabs
            label="Example tabs"
            value={tab}
            onChange={setTab}
            tabs={[
              { value: 'first', label: 'My routine' },
              { value: 'second', label: 'My availability' },
            ]}
          />
          <p className="mt-2 text-body text-muted">Showing: {tab}</p>
        </div>
      </Section>

      <Section title="Dialog, ConfirmDialog and Toaster">
        <Button variant="secondary" onClick={() => setDialogOpen(true)}>
          Open dialog
        </Button>
        <Button variant="secondary" onClick={() => setConfirmOpen(true)}>
          Open confirm
        </Button>
        <Button variant="secondary" onClick={() => notify.done('Teacher saved')}>
          Show a toast
        </Button>
      </Section>

      <Section title="EmptyState and ErrorState">
        <div className="w-full">
          <EmptyState
            icon={DoorOpen}
            title="No rooms yet."
            actions={
              <>
                <Button variant="primary" icon={Plus}>
                  Add room
                </Button>
                <Button variant="secondary">Import data</Button>
              </>
            }
          />
        </div>
        <div className="w-full">
          <ErrorState message="Could not load rooms." onRetry={() => notify.done('Tried again')} />
        </div>
      </Section>

      <Section title="The twelve course colours">
        {courseColours.map((colour, index) => (
          <div
            key={index}
            className="w-28 rounded-control border-l-4 px-2 py-1 text-detail text-text"
            style={{ backgroundColor: colour.background, borderLeftColor: colour.border }}
          >
            Colour {index}
          </div>
        ))}
      </Section>

      <Dialog
        open={dialogOpen}
        onClose={() => setDialogOpen(false)}
        title="Add teacher"
        description="Esc closes this box and the focus stays inside it."
        footer={
          <>
            <Button variant="secondary" onClick={() => setDialogOpen(false)}>
              Cancel
            </Button>
            <Button variant="primary" onClick={() => setDialogOpen(false)}>
              Save
            </Button>
          </>
        }
      >
        <Input id="demo-dialog-name" label="Name" required />
      </Dialog>

      <ConfirmDialog
        open={confirmOpen}
        onClose={() => setConfirmOpen(false)}
        onConfirm={() => {
          setConfirmOpen(false)
          notify.done('Teacher deleted')
        }}
        title="Delete teacher AA?"
        body="This cannot be undone."
        confirmLabel="Delete teacher"
      />
    </div>
  )
}
