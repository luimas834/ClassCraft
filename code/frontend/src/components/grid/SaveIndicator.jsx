import { Check, LoaderCircle } from 'lucide-react'

export default function SaveIndicator({ state }) {
  if (state === 'saving') {
    return <span className="inline-flex items-center gap-1 text-small text-muted"><LoaderCircle size={14} className="animate-spin" /> Saving…</span>
  }
  if (state === 'saved') {
    return <span className="inline-flex items-center gap-1 text-small text-success"><Check size={14} /> Saved</span>
  }
  return null
}
