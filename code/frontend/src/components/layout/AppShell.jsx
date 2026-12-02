// The frame around every committee page: the menu on the left, the bar on top.
//
// At 1024 px and wider the menu is always there. On a narrower window it is
// hidden and opens over the page from the menu button, as Part 7.3 asks.

import { useState } from 'react'
import { Outlet, useNavigate } from 'react-router-dom'

import Sidebar from './Sidebar.jsx'
import TopBar from './TopBar.jsx'
import Dialog from '../ui/Dialog.jsx'
import { useAuth } from '../../auth/AuthProvider.jsx'

export default function AppShell() {
  const [menuOpen, setMenuOpen] = useState(false)
  const navigate = useNavigate()
  const { user, signOut } = useAuth()

  return (
    <div className="flex min-h-screen bg-page">
      {/* The menu that is simply there on a wide window. */}
      <aside className="hidden shrink-0 border-r border-border bg-surface lg:block">
        <div className="flex h-14 items-center border-b border-border px-4">
          <span className="text-section font-semibold text-brand-700">ClassCraft</span>
        </div>
        <Sidebar />
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <TopBar
          user={user}
          onOpenMenu={() => setMenuOpen(true)}
          onChangePassword={() => navigate('/account/password')}
          onSignOut={signOut}
        />
        <main className="flex-1 p-4 lg:p-6">
          <Outlet />
        </main>
      </div>

      {/* The same menu on a narrow window, in a box that traps the keyboard. */}
      <Dialog
        open={menuOpen}
        onClose={() => setMenuOpen(false)}
        title="ClassCraft"
        width="small"
      >
        <Sidebar onNavigate={() => setMenuOpen(false)} />
      </Dialog>
    </div>
  )
}
