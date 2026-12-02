// A grey block in the shape of the content that is still loading.
// A list shows eight of these rows while it waits (Part 7.2).

import { cn } from '../../lib/cn.js'

export default function Skeleton({ className }) {
  return <div className={cn('animate-pulse rounded bg-border', className)} aria-hidden="true" />
}

export function SkeletonRows({ rows = 8, columns = 4 }) {
  return (
    <div role="status" aria-label="Loading">
      {Array.from({ length: rows }).map((_, rowIndex) => (
        <div key={rowIndex} className="flex h-row items-center gap-4 border-b border-border px-4">
          {Array.from({ length: columns }).map((_, columnIndex) => (
            <Skeleton key={columnIndex} className="h-3 flex-1" />
          ))}
        </div>
      ))}
    </div>
  )
}
