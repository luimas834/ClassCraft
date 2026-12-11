import Button from '../ui/Button.jsx'

export default function ClashPopover({ drop, onPlaceAnyway, onCancel, busy = false }) {
  if (!drop) return null
  const count = drop.option?.reasons?.length ?? 1
  return (
    <div role="dialog" aria-modal="true" aria-labelledby="clash-title"
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/30 p-4">
      <div className="w-full max-w-md rounded-control border border-danger bg-surface p-4 shadow-lg">
        <h2 id="clash-title" className="mb-2 text-section font-semibold text-text">
          This causes {count} {count === 1 ? 'clash' : 'clashes'}
        </h2>
        <ul className="mb-4 list-disc pl-5 text-small text-text">
          {(drop.option?.reasons ?? []).slice(0, 2).map((reason, index) => <li key={`${reason.rule}-${index}`}>{reason.text}</li>)}
        </ul>
        <div className="flex justify-end gap-2">
          <Button variant="secondary" onClick={onCancel}>Cancel</Button>
          <Button variant="danger" loading={busy} onClick={onPlaceAnyway}>Place anyway</Button>
        </div>
      </div>
    </div>
  )
}
