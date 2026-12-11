// SCR-19 Rules.
//
// Three kinds of rule, kept apart on purpose. Basic rules are always on,
// because a routine that breaks them is not a routine: nobody can be in two
// places at once. Rules you can switch are real choices the department makes.
// Specific rules are facts about one lesson or one room, written as data.
//
// Nothing here has a Save button. Each control saves itself and says so, and
// an info banner says what everybody asks first: changing a rule does not
// rewrite the routines that already exist.

import { useState } from 'react'
import { ChevronDown, ChevronRight, Info, Lock, RotateCcw } from 'lucide-react'

import RuleRow from './RuleRow.jsx'
import PreferenceRow from './PreferenceRow.jsx'
import AddRuleMenu from './AddRuleMenu.jsx'
import SpecificRules from './SpecificRules.jsx'
import { useResetRules, useRules, useUpdateRule } from '../../api/rules.js'
import { useDashboard } from '../../api/dashboard.js'
import Button from '../../components/ui/Button.jsx'
import ConfirmDialog from '../../components/ui/ConfirmDialog.jsx'
import ErrorState from '../../components/ui/ErrorState.jsx'
import PageHeader from '../../components/ui/PageHeader.jsx'
import Skeleton from '../../components/ui/Skeleton.jsx'
import { notify } from '../../components/ui/Toaster.jsx'

const SAVE_FAILED = 'Could not save the rule. Try again.'

function Section({ title, action, children }) {
  return (
    <section className="mb-4 overflow-hidden rounded-control border border-border bg-surface">
      <div className="flex items-center justify-between gap-3 border-b border-border px-4 py-3">
        <h2 className="text-section font-medium text-text">{title}</h2>
        {action}
      </div>
      {children}
    </section>
  )
}

export default function RulesPage() {
  const { data, isPending, isError, refetch } = useRules()
  // Only for the note under the room-size rule: it says how much is missing.
  const dashboard = useDashboard()

  const update = useUpdateRule()
  const reset = useResetRules()

  const [showBasic, setShowBasic] = useState(false)
  const [askReset, setAskReset] = useState(false)

  async function toggle(code, enabled) {
    try {
      await update.mutateAsync({ code, enabled })
      return true
    } catch {
      // The hook has already put the switch back; this says why.
      notify.problem(SAVE_FAILED)
      return false
    }
  }

  async function savePreference(code, change) {
    try {
      await update.mutateAsync({ code, ...change })
      notify.done('Rule saved')
      return true
    } catch (error) {
      notify.problem(error.message || SAVE_FAILED)
      return false
    }
  }

  async function confirmReset() {
    try {
      await reset.mutateAsync()
      notify.done('Rules put back to their defaults')
      setAskReset(false)
    } catch (error) {
      notify.problem(error.message)
    }
  }

  if (isPending) {
    return (
      <div>
        <PageHeader title="Rules" />
        <Skeleton className="mb-3 h-24" />
        <Skeleton className="h-64" />
      </div>
    )
  }

  if (isError) {
    return (
      <div>
        <PageHeader title="Rules" />
        <div className="rounded-control border border-border bg-surface">
          <ErrorState message="Could not load the rules." onRetry={refetch} />
        </div>
      </div>
    )
  }

  const sizesMissing = missingSizesNote(dashboard.data)

  return (
    <div>
      <PageHeader title="Rules">
        <Button variant="secondary" icon={RotateCcw} onClick={() => setAskReset(true)}>
          Reset to defaults
        </Button>
      </PageHeader>

      <div className="mb-4 flex items-start gap-2 rounded-control border border-info-bg bg-info-bg px-4 py-3">
        <Info className="mt-0.5 h-4 w-4 flex-shrink-0 text-info" aria-hidden="true" />
        <p className="text-small text-text">
          Changes apply to the next generation. Existing routines do not change.
        </p>
      </div>

      <Section
        title={`Basic rules — always on (${data.core.length})`}
        action={
          <Button
            variant="ghost"
            icon={showBasic ? ChevronDown : ChevronRight}
            onClick={() => setShowBasic(!showBasic)}
          >
            {showBasic ? 'Hide' : 'Show'}
          </Button>
        }
      >
        {/* Closed by default: eight rules nobody can change are reference
            material, not something to scroll past every visit. */}
        {showBasic && (
          <ul className="divide-y divide-border">
            {data.core.map((rule) => (
              <li key={rule.code} className="flex items-start gap-3 px-4 py-3">
                <Lock className="mt-0.5 h-4 w-4 flex-shrink-0 text-muted" aria-hidden="true" />
                <div>
                  <p className="text-body font-medium text-text">{rule.title}</p>
                  <p className="text-small text-muted">{rule.description}</p>
                </div>
              </li>
            ))}
          </ul>
        )}
      </Section>

      <Section title="Rules you can switch">
        {data.switches.map((rule) => (
          <RuleRow
            key={rule.code}
            rule={rule}
            note={rule.code === 'H12' ? sizesMissing : null}
            onToggle={(next) => toggle(rule.code, next)}
          />
        ))}
      </Section>

      <Section title="Preferences">
        {data.preferences.map((rule) => (
          <PreferenceRow
            key={rule.code}
            rule={rule}
            onToggle={(enabled) => toggle(rule.code, enabled)}
            onSave={(change) => savePreference(rule.code, change)}
          />
        ))}
      </Section>

      <Section
        title={`Specific rules (${data.specific.length})`}
        action={<AddRuleMenu onSaved={refetch} />}
      >
        <SpecificRules rules={data.specific} />
      </Section>

      <ConfirmDialog
        open={askReset}
        onClose={() => setAskReset(false)}
        onConfirm={confirmReset}
        confirmLoading={reset.isPending}
        title="Put all rules and weights back to their defaults?"
        body="Every switch, weight and parameter goes back to how it started."
        confirmLabel="Reset to defaults"
      />
    </div>
  )
}

/** How many classes and rooms have no size, for the note under H12. */
function missingSizesNote(dashboard) {
  if (!dashboard || !dashboard.counts) {
    return null
  }
  const { classes_without_size: classes, rooms_without_capacity: rooms } = dashboard.counts
  if (!classes && !rooms) {
    return null
  }
  const parts = []
  if (classes) {
    parts.push(`${classes} classes`)
  }
  if (rooms) {
    parts.push(`${rooms} rooms`)
  }
  return `Sizes are missing for ${parts.join(' and ')}.`
}
