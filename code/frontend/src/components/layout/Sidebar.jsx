// The menu on the left of every committee page.
//
// The groups and the labels are exactly the ones in the layout of Part 7.3.
// The open page is marked with the brand background, and the link also carries
// aria-current, so the mark is not only a colour.

import { NavLink } from 'react-router-dom'

import { cn } from '../../lib/cn.js'

// One entry: where it goes and what it is called on screen.
export const SIDEBAR_GROUPS = [
  {
    title: null,
    items: [{ to: '/app', label: 'Dashboard', end: true }],
  },
  {
    title: 'DATA',
    items: [
      { to: '/app/data/teachers', label: 'Teachers' },
      { to: '/app/data/rooms', label: 'Rooms' },
      { to: '/app/data/classes', label: 'Classes' },
      { to: '/app/data/courses', label: 'Courses' },
      { to: '/app/data/lessons', label: 'Lessons' },
      { to: '/app/data/time-off', label: 'Time off' },
      { to: '/app/data/grid', label: 'Period grid' },
      { to: '/app/import', label: 'Import' },
    ],
  },
  {
    title: 'ROUTINE',
    items: [
      { to: '/app/rules', label: 'Rules' },
      { to: '/app/generate', label: 'Generate' },
      { to: '/app/routines', label: 'Routines' },
      { to: '/app/repair', label: 'Repair' },
    ],
  },
  {
    title: 'ADMIN',
    items: [
      { to: '/app/users', label: 'Users' },
      { to: '/app/settings', label: 'Settings' },
      { to: '/app/activity', label: 'Activity' },
    ],
  },
]

export default function Sidebar({ onNavigate }) {
  return (
    <nav aria-label="Main menu" className="flex w-sidebar flex-col gap-4 p-3">
      {SIDEBAR_GROUPS.map((group, index) => (
        <div key={group.title ?? `group-${index}`} className="flex flex-col gap-0.5">
          {group.title && (
            <p className="px-3 pb-1 text-detail font-semibold tracking-wide text-muted">
              {group.title}
            </p>
          )}
          {group.items.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              // Closes the menu again on a phone, where it covers the page.
              onClick={onNavigate}
              className={({ isActive }) =>
                cn(
                  'rounded-control px-3 py-2 text-body transition-colors',
                  isActive
                    ? 'bg-brand-50 font-medium text-brand-700'
                    : 'text-text hover:bg-page',
                )
              }
            >
              {item.label}
            </NavLink>
          ))}
        </div>
      ))}
    </nav>
  )
}
