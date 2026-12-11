import { useEffect, useState } from 'react'

export default function PreferenceRow({ rule, onToggle, onSave }) {
  const [weight, setWeight] = useState(rule.weight ?? 0)
  const [maxConsecutive, setMaxConsecutive] = useState(rule.params?.max_consecutive ?? 3)
  const [saving, setSaving] = useState(false)
  const [saved, setSaved] = useState(false)
  const maxError = rule.code === 'S4' && (maxConsecutive < 1 || maxConsecutive > 6)
    ? 'Enter a number from 1 to 6.'
    : null

  useEffect(() => {
    setWeight(rule.weight ?? 0)
    setMaxConsecutive(rule.params?.max_consecutive ?? 3)
  }, [rule.weight, rule.params?.max_consecutive])

  async function saveWeight() {
    if (Number(weight) === Number(rule.weight)) return
    if (weight < 0 || weight > 10 || !Number.isInteger(Number(weight))) return
    setSaving(true)
    const okay = await onSave({ weight: Number(weight) })
    setSaved(Boolean(okay))
    setSaving(false)
  }

  async function saveMaximum() {
    if (Number(maxConsecutive) === Number(rule.params?.max_consecutive ?? 3)) return
    if (maxConsecutive < 1 || maxConsecutive > 6 || !Number.isInteger(Number(maxConsecutive))) return
    setSaving(true)
    const okay = await onSave({ params: { max_consecutive: Number(maxConsecutive) } })
    setSaved(Boolean(okay))
    setSaving(false)
  }

  return (
    <div className="border-b border-border px-4 py-3 last:border-b-0">
      <div className="flex items-start gap-3">
        <input
          type="checkbox"
          checked={Boolean(rule.enabled)}
          onChange={(event) => onToggle(event.target.checked)}
          aria-label={`Enable ${rule.title}`}
          className="mt-1"
        />
        <div className="min-w-0 flex-1">
          <p className="text-body font-medium text-text">{rule.title}</p>
          <p className="text-small text-muted">{rule.description}</p>
          <div className="mt-3 flex flex-wrap items-center gap-3">
            <label className="flex min-w-[220px] flex-1 items-center gap-3 text-small">
              <span>Weight</span>
              <input
                type="range"
                min="0"
                max="10"
                step="1"
                value={weight}
                disabled={!rule.enabled}
                onChange={(event) => { setWeight(Number(event.target.value)); setSaved(false) }}
                onPointerUp={saveWeight}
                onKeyUp={(event) => {
                  if (event.key.startsWith('Arrow')) saveWeight()
                }}
                onBlur={saveWeight}
                className="min-w-0 flex-1"
              />
              <output className="w-6 text-right tabular-nums">{weight}</output>
            </label>
            {rule.code === 'S4' && (
              <label className="flex items-center gap-2 text-small">
                At most
                <input
                  type="number"
                  min="1"
                  max="6"
                  value={maxConsecutive}
                  disabled={!rule.enabled}
                  onChange={(event) => { setMaxConsecutive(Number(event.target.value)); setSaved(false) }}
                  onBlur={saveMaximum}
                  className="h-control w-16 rounded-control border border-border px-2"
                />
                periods in a row
                {maxError && <span className="text-danger">{maxError}</span>}
              </label>
            )}
            {saving && <span className="text-small text-muted">Saving…</span>}
            {saved && !saving && <span className="text-small text-success">Saved</span>}
          </div>
        </div>
      </div>
    </div>
  )
}
