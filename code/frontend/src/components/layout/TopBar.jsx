// The bar across the top of every committee page.
//
// It says which department and semester are being worked on, offers the public
// page in a new tab, and holds the user menu. The menu button on the left is
// shown only on a narrow window, where the sidebar is hidden.

import { ExternalLink, Menu as MenuIcon } from 'lucide-react'

import JobChip from './JobChip.jsx'
import UserMenu from './UserMenu.jsx'
import IconButton from '../ui/IconButton.jsx'
import { labels } from '../../lib/labels.js'

export default function TopBar({ user, onOpenMenu, onChangePassword, onSignOut }) {
  return (
    <header className="flex h-14 items-center gap-3 border-b border-border bg-surface px-4">
      <div className="lg:hidden">
        <IconButton icon={MenuIcon} label="Open the menu" onClick={onOpenMenu} />
      </div>

      <p className="text-body text-muted">
        {labels.departmentShort} · {labels.semester}
      </p>

      <div className="ml-auto flex items-center gap-2">
        <JobChip />
        <a
          href="/"
          target="_blank"
          rel="noreferrer"
          className="inline-flex h-control items-center gap-1 rounded-control px-3 text-body
                     text-brand-700 hover:bg-brand-50"
        >
          View public page
          <ExternalLink size={16} aria-hidden="true" />
        </a>
        <UserMenu user={user} onChangePassword={onChangePassword} onSignOut={onSignOut} />
      </div>
    </header>
  )
}
