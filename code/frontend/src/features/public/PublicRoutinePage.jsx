// SCR-01 Public routine: what a student sees, with no account at all.
//
// It reads the frozen copy of the published routine and nothing else. The
// last class chosen is remembered in the browser, so coming back shows the
// right routine at once.

import { CalendarDays } from 'lucide-react'
import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'

import { usePublicInfo, usePublicRoutine } from '../../api/public.js'
import DayList from '../../components/grid/DayList.jsx'
import Legend from '../../components/grid/Legend.jsx'
import RoutineGrid from '../../components/grid/RoutineGrid.jsx'
import ViewPicker, { placeholderFor } from '../../components/grid/ViewPicker.jsx'
import WeekToggle from '../../components/grid/WeekToggle.jsx'
import { belongsTo, itemsOf } from '../../components/grid/layout.js'
import EmptyState from '../../components/ui/EmptyState.jsx'
import ErrorState from '../../components/ui/ErrorState.jsx'
import { SkeletonRows } from '../../components/ui/Skeleton.jsx'

export const NOT_PUBLISHED = 'The routine has not been published yet. Please check again later.'
export const NOTHING_CHOSEN = 'Choose a class to see its routine.'

// Part 7.9: below this width the grid becomes a day list.
const PHONE_WIDTH = 768

const REMEMBERED = 'classcraft.public.choice'

/** What was chosen last time, or nothing when the browser forbids storage. */
export function readChoice() {
  try {
    const saved = window.localStorage.getItem(REMEMBERED)
    return saved ? JSON.parse(saved) : null
  } catch {
    // A private window can refuse localStorage. Forgetting is not a fault.
    return null
  }
}

export function rememberChoice(choice) {
  try {
    window.localStorage.setItem(REMEMBERED, JSON.stringify(choice))
  } catch {
    // Nothing to do: the page works without remembering.
  }
}

function useIsPhone() {
  const [phone, setPhone] = useState(
    () => typeof window !== 'undefined' && window.innerWidth < PHONE_WIDTH,
  )

  useEffect(() => {
    function measure() {
      setPhone(window.innerWidth < PHONE_WIDTH)
    }
    window.addEventListener('resize', measure)
    return () => window.removeEventListener('resize', measure)
  }, [])

  return phone
}

export default function PublicRoutinePage() {
  const info = usePublicInfo()
  const routine = usePublicRoutine()
  const [params, setParams] = useSearchParams()
  const phone = useIsPhone()

  const saved = readChoice()
  const viewKind = params.get('view') || saved?.view || 'class'
  const week = params.get('week') || 'both'
  const itemId = params.get('id') || saved?.itemId || null

  function goTo(next) {
    const updated = new URLSearchParams(params)
    updated.set('view', next.view ?? viewKind)
    if (next.itemId) {
      updated.set('id', String(next.itemId))
    } else {
      updated.delete('id')
    }
    if (next.week) {
      updated.set('week', next.week)
    }
    setParams(updated, { replace: true })
    rememberChoice({ view: next.view ?? viewKind, itemId: next.itemId ?? null })
  }

  if (routine.isPending || info.isPending) {
    return <SkeletonRows rows={6} columns={6} />
  }

  if (routine.error?.status === 404) {
    return <EmptyState icon={CalendarDays} title={NOT_PUBLISHED} />
  }

  if (routine.isError) {
    return <ErrorState message="Could not load the routine." onRetry={routine.refetch} />
  }

  const view = routine.data

  // A routine with exactly one class needs no choosing.
  const items = itemsOf(view, viewKind)
  const chosen = itemId ?? (items.length === 1 ? String(items[0].id) : null)
  const mine = (view.cards ?? []).filter((card) => belongsTo(card, viewKind, chosen))

  return (
    <div>
      {info.data?.published_at && (
        <p className="mb-3 text-body text-muted">
          Published {new Date(info.data.published_at).toLocaleDateString('en-GB')}
        </p>
      )}

      <div className="mb-3 flex flex-wrap items-center gap-3">
        <ViewPicker view={view} viewKind={viewKind} itemId={chosen} onChange={goTo} />
        <WeekToggle view={view} week={week} onChange={(next) => goTo({ week: next, itemId: chosen })} />
      </div>

      {!chosen ? (
        <EmptyState title={viewKind === 'class' ? NOTHING_CHOSEN : placeholderFor(viewKind)} />
      ) : phone ? (
        <DayList view={view} cards={mine} viewKind={viewKind} week={week} />
      ) : (
        <>
          <RoutineGrid view={view} viewKind={viewKind} itemId={chosen} week={week} />
          <Legend view={view} />
        </>
      )}
    </div>
  )
}
