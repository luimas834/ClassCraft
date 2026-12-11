import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'

import { useClasses } from '../../api/classes.js'
import { useGrid } from '../../api/grid.js'
import { useLessons, useFixCard } from '../../api/lessons.js'
import { useRooms } from '../../api/rooms.js'
import { useSaveTimeOff, useTimeOff } from '../../api/timeOff.js'
import Button from '../../components/ui/Button.jsx'
import { notify } from '../../components/ui/Toaster.jsx'

export default function AddRuleMenu({ onSaved }) {
  const [kind, setKind] = useState(null)
  const [menuOpen, setMenuOpen] = useState(false)
  const [lessonId, setLessonId] = useState('')
  const [cardId, setCardId] = useState('')
  const [ownerId, setOwnerId] = useState('')
  const [dayId, setDayId] = useState('')
  const [periodId, setPeriodId] = useState('')
  const [reason, setReason] = useState('Reserved by the routine committee')

  const lessons = useLessons({ page: 1, page_size: 200 })
  const rooms = useRooms({ page: 1, page_size: 200 })
  const classes = useClasses({ page: 1, page_size: 200 })
  const grid = useGrid()
  const owner = kind === 'room' ? 'room' : 'class'
  const timeOff = useTimeOff(owner, ownerId)
  const saveTimeOff = useSaveTimeOff()
  const fixCard = useFixCard()

  const lesson = useMemo(
    () => (lessons.data?.items ?? []).find((item) => String(item.id) === String(lessonId)),
    [lessons.data, lessonId],
  )
  const selectedCard = lesson?.cards?.find((item) => String(item.id) === String(cardId))
  const days = grid.data?.days ?? []
  const periods = grid.data?.periods ?? []
  const owners = kind === 'room' ? rooms.data?.items ?? [] : classes.data?.items ?? []
  const saving = saveTimeOff.isPending || fixCard.isPending

  function open(next) {
    setKind(next)
    setMenuOpen(false)
    setOwnerId('')
    setLessonId('')
    setCardId('')
    setDayId('')
    setPeriodId('')
  }

  async function save() {
    try {
      if (kind === 'fix') {
        await fixCard.mutateAsync({
          cardId: Number(cardId),
          day_id: Number(dayId),
          period_id: Number(periodId),
          reason: 'committee',
        })
      } else {
        const cells = (timeOff.data?.cells ?? []).filter(
          (cell) => !(cell.day_id === Number(dayId) && cell.period_id === Number(periodId)),
        )
        cells.push({
          day_id: Number(dayId),
          period_id: Number(periodId),
          status: 'unavailable',
          reason: reason.trim() || null,
        })
        await saveTimeOff.mutateAsync({ owner, id: Number(ownerId), cells })
      }
      notify.done('Rule saved')
      setKind(null)
      onSaved?.()
    } catch (error) {
      notify.problem(error.message || 'Could not save the rule.')
    }
  }

  const ready = kind === 'fix'
    ? Boolean(selectedCard && dayId && periodId)
    : Boolean(ownerId && dayId && periodId && timeOff.data && !timeOff.isPending)

  return (
    <div className="relative">
      <Button variant="primary" onClick={() => setMenuOpen((value) => !value)}>Add rule</Button>
      {menuOpen && (
        <div className="absolute right-0 top-full z-30 mt-1 w-64 rounded-control border border-border bg-surface p-2 shadow-lg">
          <button className="block w-full rounded px-3 py-2 text-left text-body hover:bg-page" onClick={() => open('fix')}>Fix a lesson to a slot</button>
          <button className="block w-full rounded px-3 py-2 text-left text-body hover:bg-page" onClick={() => open('room')}>Reserve a room</button>
          <button className="block w-full rounded px-3 py-2 text-left text-body hover:bg-page" onClick={() => open('class')}>Block time for a class</button>
          <Link className="block rounded px-3 py-2 text-body text-brand-700 hover:bg-page" to="/app/data/time-off" onClick={() => setMenuOpen(false)}>A teacher is not available</Link>
        </div>
      )}

      {kind && (
        <div role="dialog" aria-modal="true" className="fixed inset-0 z-50 flex items-center justify-center bg-black/30 p-4">
          <div className="w-full max-w-lg rounded-control border border-border bg-surface p-4 shadow-lg">
            <h2 className="mb-3 text-section font-semibold">
              {kind === 'fix' ? 'Fix a lesson to a slot' : kind === 'room' ? 'Reserve a room' : 'Block time for a class'}
            </h2>

            {kind === 'fix' ? (
              <>
                <label className="mb-3 grid gap-1 text-small">Lesson
                  <select value={lessonId} onChange={(event) => { setLessonId(event.target.value); setCardId('') }} className="h-control rounded-control border border-border px-2">
                    <option value="">Choose a lesson…</option>
                    {(lessons.data?.items ?? []).map((item) => <option key={item.id} value={item.id}>{item.course.code} · {item.id}</option>)}
                  </select>
                </label>
                <label className="mb-3 grid gap-1 text-small">Card
                  <select value={cardId} onChange={(event) => setCardId(event.target.value)} className="h-control rounded-control border border-border px-2">
                    <option value="">Choose a card…</option>
                    {(lesson?.cards ?? []).map((item) => <option key={item.id} value={item.id}>Card {item.ordinal}</option>)}
                  </select>
                </label>
              </>
            ) : (
              <>
                <label className="mb-3 grid gap-1 text-small">{kind === 'room' ? 'Room' : 'Class'}
                  <select value={ownerId} onChange={(event) => setOwnerId(event.target.value)} className="h-control rounded-control border border-border px-2">
                    <option value="">Choose one…</option>
                    {owners.map((item) => <option key={item.id} value={item.id}>{item.code ? `${item.code} — ${item.name}` : item.name}</option>)}
                  </select>
                </label>
                <label className="mb-3 grid gap-1 text-small">Reason
                  <input value={reason} onChange={(event) => setReason(event.target.value)} maxLength={100} className="h-control rounded-control border border-border px-2" />
                </label>
              </>
            )}

            <div className="mb-3 grid gap-3 sm:grid-cols-2">
              <label className="grid gap-1 text-small">Day
                <select value={dayId} onChange={(event) => setDayId(event.target.value)} className="h-control rounded-control border border-border px-2">
                  <option value="">Choose a day…</option>
                  {days.filter((day) => day.is_active !== false).map((day) => <option key={day.id} value={day.id}>{day.name}</option>)}
                </select>
              </label>
              <label className="grid gap-1 text-small">Period
                <select value={periodId} onChange={(event) => setPeriodId(event.target.value)} className="h-control rounded-control border border-border px-2">
                  <option value="">Choose a period…</option>
                  {periods.map((period) => <option key={period.id} value={period.id}>{period.number} · {period.start_time ?? period.start}</option>)}
                </select>
              </label>
            </div>

            <div className="flex justify-end gap-2">
              <Button variant="secondary" disabled={saving} onClick={() => setKind(null)}>Cancel</Button>
              <Button variant="primary" disabled={!ready || saving} loading={saving} onClick={save}>Save rule</Button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
