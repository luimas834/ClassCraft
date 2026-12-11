import { useEffect, useMemo, useState } from 'react'

import { useSettings, useUpdateSettings } from '../../api/settings.js'
import { useDashboard } from '../../api/dashboard.js'
import Button from '../../components/ui/Button.jsx'
import ErrorState from '../../components/ui/ErrorState.jsx'
import PageHeader from '../../components/ui/PageHeader.jsx'
import Skeleton from '../../components/ui/Skeleton.jsx'
import { notify } from '../../components/ui/Toaster.jsx'
import { APP_TIMEZONE } from '../../lib/format.js'

function Section({ title, children }) {
  return (
    <section className="mb-4 rounded-control border border-border bg-surface">
      <h2 className="border-b border-border px-4 py-3 text-section font-semibold">{title}</h2>
      <div className="grid gap-3 p-4">{children}</div>
    </section>
  )
}

function Field({ label, value, onChange, maxLength = 80, error, type = 'text' }) {
  return (
    <label className="grid gap-1 text-body text-text">
      <span>{label} *</span>
      <input
        type={type}
        value={value ?? ''}
        maxLength={maxLength}
        onChange={(event) => onChange(event.target.value)}
        className="h-control rounded-control border border-border bg-surface px-3"
      />
      {error && <span className="text-small text-danger">{error}</span>}
    </label>
  )
}

export default function SettingsPage() {
  const settings = useSettings()
  const dashboard = useDashboard()
  const update = useUpdateSettings()
  const [draft, setDraft] = useState(null)

  useEffect(() => {
    if (settings.data) setDraft(settings.data)
  }, [settings.data])

  const changed = useMemo(
    () => Boolean(draft && settings.data && JSON.stringify(draft) !== JSON.stringify(settings.data)),
    [draft, settings.data],
  )

  if (settings.isPending) {
    return <div><PageHeader title="Settings" /><Skeleton className="mb-3 h-40" /><Skeleton className="h-40" /></div>
  }
  if (settings.isError || !draft) {
    return <div><PageHeader title="Settings" /><ErrorState message="Could not load settings." onRetry={settings.refetch} /></div>
  }

  const today = new Intl.DateTimeFormat('en-CA', { timeZone: APP_TIMEZONE }).format(new Date())
  const nameError = (value) => !value?.trim() ? 'Enter a name.' : value.length > 80 ? 'Use 80 characters or fewer.' : null
  const weekError = !draft.week_a_label?.trim() || !draft.week_b_label?.trim()
    ? 'Enter a label.'
    : draft.week_a_label.trim() === draft.week_b_label.trim()
      ? 'The two labels must be different.'
      : null
  const deadlineError = draft.availability_deadline && draft.availability_deadline < today
    ? 'Choose today or a later date.'
    : null
  const valid = !nameError(draft.institution_name) && !nameError(draft.department_name)
    && !nameError(draft.semester_name) && !weekError && !deadlineError

  function change(field, value) {
    setDraft((current) => ({ ...current, [field]: value }))
  }

  async function save() {
    try {
      await update.mutateAsync({
        institution_name: draft.institution_name.trim(),
        department_name: draft.department_name.trim(),
        semester_name: draft.semester_name.trim(),
        week_a_label: draft.week_a_label.trim(),
        week_b_label: draft.week_b_label.trim(),
        availability_window_open: draft.availability_window_open,
        availability_deadline: draft.availability_deadline || null,
      })
      notify.done('Settings saved')
    } catch (error) {
      notify.problem(error.message || 'Could not save settings.')
    }
  }

  return (
    <div>
      <PageHeader title="Settings" />
      <Section title="Names">
        <Field label="Institution" value={draft.institution_name} onChange={(value) => change('institution_name', value)} error={nameError(draft.institution_name)} />
        <Field label="Department" value={draft.department_name} onChange={(value) => change('department_name', value)} error={nameError(draft.department_name)} />
        <Field label="Semester" value={draft.semester_name} onChange={(value) => change('semester_name', value)} error={nameError(draft.semester_name)} />
      </Section>

      <Section title="Weeks">
        <div className="grid gap-3 sm:grid-cols-2">
          <Field label="Week A label" maxLength={20} value={draft.week_a_label} onChange={(value) => change('week_a_label', value)} error={weekError} />
          <Field label="Week B label" maxLength={20} value={draft.week_b_label} onChange={(value) => change('week_b_label', value)} error={weekError} />
        </div>
      </Section>

      <Section title="Teacher availability">
        <label className="flex items-center gap-2 text-body">
          <input
            type="checkbox"
            checked={Boolean(draft.availability_window_open)}
            onChange={(event) => change('availability_window_open', event.target.checked)}
          />
          Teachers can submit their availability now
        </label>
        <label className="grid max-w-sm gap-1 text-body">
          Deadline
          <input
            type="date"
            min={today}
            value={draft.availability_deadline ?? ''}
            onChange={(event) => change('availability_deadline', event.target.value || null)}
            className="h-control rounded-control border border-border bg-surface px-3"
          />
          {deadlineError && <span className="text-small text-danger">{deadlineError}</span>}
        </label>
        <p className="text-small text-muted">
          {dashboard.data?.availability?.submitted ?? 0} of {dashboard.data?.availability?.total ?? 0} teachers have submitted
        </p>
      </Section>

      <div className="flex justify-end gap-2">
        <Button variant="secondary" disabled={!changed || update.isPending} onClick={() => setDraft(settings.data)}>
          Discard changes
        </Button>
        <Button variant="primary" disabled={!changed || !valid || update.isPending} loading={update.isPending} onClick={save}>
          Save changes
        </Button>
      </div>
    </div>
  )
}
