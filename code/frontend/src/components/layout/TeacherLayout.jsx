// The frame around a teacher's two pages.
//
// A teacher has three links and no menu on the left (Part 7.3): their own
// routine, their own time off, and the department routine, which is the public
// page and opens in a new tab.

import { ExternalLink } from 'lucide-react'
import { NavLink, Outlet, useNavigate } from 'react-router-dom'

import UserMenu from './UserMenu.jsx'
import { useAuth } from '../../auth/AuthProvider.jsx'
import { cn } from '../../lib/cn.js'
import { labels } from '../../lib/labels.js'

const TABS = [
  { to: '/teacher', label: 'My routine', end: true },
  { to: '/teacher/availability', label: 'My availability' },
]

export default function TeacherLayout() {
  const { user, signOut } = useAuth()
  const navigate = useNavigate()

  return (
    <div className="min-h-screen bg-page">
      <header className="border-b border-border bg-surface px-4">
        <div className="flex h-14 items-center gap-4">
          <span className="text-section font-semibold text-brand-700">ClassCraft</span>
          <p className="hidden text-body text-muted sm:block">
            {labels.departmentShort} · {labels.semester}
          </p>
          <div className="ml-auto">
            <UserMenu
              user={user}
              onChangePassword={() => navigate('/account/password')}
              onSignOut={signOut}
            />
          </div>
        </div>

        <nav aria-label="Teacher pages" className="flex gap-1">
          {TABS.map((tab) => (
            <NavLink
              key={tab.to}
              to={tab.to}
              end={tab.end}
              className={({ isActive }) =>
                cn(
                  '-mb-px border-b-2 px-3 py-2 text-body font-medium transition-colors',
                  isActive
                    ? 'border-brand-600 text-brand-700'
                    : 'border-transparent text-muted hover:text-text',
                )
              }
            >
              {tab.label}
            </NavLink>
          ))}
          <a
            href="/"
            target="_blank"
            rel="noreferrer"
            className="-mb-px inline-flex items-center gap-1 border-b-2 border-transparent px-3
                       py-2 text-body font-medium text-muted hover:text-text"
          >
            Department routine
            <ExternalLink size={14} aria-hidden="true" />
          </a>
        </nav>
      </header>

      <main className="p-4 lg:p-6">
        <Outlet />
      </main>
    </div>
  )
}
