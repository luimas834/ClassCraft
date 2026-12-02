// The button in the top right with the signed-in person's name.
//
// It holds the two actions every signed-in page offers: changing the password
// and signing out. Headless UI gives it keyboard control and closes it on Esc.

import { Menu, MenuButton, MenuItem, MenuItems } from '@headlessui/react'
import { ChevronDown } from 'lucide-react'

import { cn } from '../../lib/cn.js'

const ROLE_WORDS = {
  committee: 'Routine committee',
  teacher: 'Teacher',
}

export default function UserMenu({ user, onChangePassword, onSignOut }) {
  const name = user ? user.full_name : 'Signed in'

  return (
    <Menu as="div" className="relative">
      <MenuButton
        className="inline-flex h-control items-center gap-1 rounded-control border border-border
                   bg-surface px-3 text-body text-text hover:bg-page"
      >
        {name}
        <ChevronDown size={16} aria-hidden="true" />
      </MenuButton>
      <MenuItems
        className="absolute right-0 z-30 mt-1 w-56 rounded-control border border-border
                   bg-surface py-1 shadow-lg focus:outline-none"
      >
        {/* The name and the role are text, not actions. */}
        <div className="border-b border-border px-3 py-2">
          <p className="text-body font-medium text-text">{name}</p>
          {user && <p className="text-detail text-muted">{ROLE_WORDS[user.role] ?? user.role}</p>}
        </div>
        {/* Left out on the change-password page itself. */}
        {onChangePassword && (
          <MenuItem>
            {({ focus }) => (
              <button
                type="button"
                onClick={onChangePassword}
                className={cn('block w-full px-3 py-2 text-left text-body', focus && 'bg-page')}
              >
                Change password
              </button>
            )}
          </MenuItem>
        )}
        <MenuItem>
          {({ focus }) => (
            <button
              type="button"
              onClick={onSignOut}
              className={cn('block w-full px-3 py-2 text-left text-body', focus && 'bg-page')}
            >
              Sign out
            </button>
          )}
        </MenuItem>
      </MenuItems>
    </Menu>
  )
}
