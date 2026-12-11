// Which page belongs to which address, and who may open it.
//
// Every route of Part 7.3 is here. A screen that is not built yet shows the
// Placeholder page with its screen number, so the menu is never a dead end.

import { Outlet } from 'react-router-dom'
import ConflictExplanationPage from './features/jobs/ConflictExplanationPage.jsx'
import { AuthProvider } from './auth/AuthProvider.jsx'
import RequireRole, { RequireSignedIn } from './auth/RequireRole.jsx'
import AppShell from './components/layout/AppShell.jsx'
import PublicLayout from './components/layout/PublicLayout.jsx'
import TeacherLayout from './components/layout/TeacherLayout.jsx'
import ChangePasswordPage from './features/auth/ChangePasswordPage.jsx'
import SignInPage from './features/auth/SignInPage.jsx'
import ClassesPage from './features/classes/ClassesPage.jsx'
import CoursesPage from './features/courses/CoursesPage.jsx'
import DashboardPage from './features/dashboard/DashboardPage.jsx'
import GeneratePage from './features/generate/GeneratePage.jsx'
import PeriodGridPage from './features/grid/PeriodGridPage.jsx'
import ImportPage from './features/import/ImportPage.jsx'
import LessonsPage from './features/lessons/LessonsPage.jsx'
import ComponentsPage from './features/dev/ComponentsPage.jsx'
import ErrorBoundary from './features/errors/ErrorBoundary.jsx'
import { NotFoundPage } from './features/errors/ErrorPages.jsx'
import Placeholder from './features/placeholder/Placeholder.jsx'
import PublicRoutinePage from './features/public/PublicRoutinePage.jsx'
import RoomsPage from './features/rooms/RoomsPage.jsx'
import RoutinePage from './features/routines/RoutinePage.jsx'
import RoutineComparePage from './features/routines/RoutineComparePage.jsx'
import RoutinesPage from './features/routines/RoutinesPage.jsx'
import RulesPage from './features/rules/RulesPage.jsx'
import TimeOffPage from './features/timeoff/TimeOffPage.jsx'
import UsersPage from './features/users/UsersPage.jsx'
import TeachersPage from './features/teachers/TeachersPage.jsx'
import SettingsPage from './features/settings/SettingsPage.jsx'
import ActivityPage from './features/activity/ActivityPage.jsx'

// Saves writing the same two lines for every screen that is still to come.
function soon(screen, name) {
  return { element: <Placeholder screen={screen} name={name} /> }
}

// Everything sits inside this: the question "who am I?" is asked once, and a
// crash anywhere below shows the "Something went wrong" page of SCR-04.
function Root() {
  return (
    <AuthProvider>
      <ErrorBoundary>
        <Outlet />
      </ErrorBoundary>
    </AuthProvider>
  )
}

export const routes = [
  {
    element: <Root />,
    children: [
      {
        element: <PublicLayout />,
        children: [{ index: true, element: <PublicRoutinePage /> }],
      },
      { path: '/login', element: <SignInPage /> },

      // Both roles may change their own password.
      {
        element: <RequireSignedIn />,
        children: [{ path: '/account/password', element: <ChangePasswordPage /> }],
      },

      {
        path: '/app',
        element: <RequireRole role="committee" />,
        children: [
          {
            element: <AppShell />,
            children: [
              { index: true, element: <DashboardPage /> },
              { path: 'data/teachers', element: <TeachersPage /> },
              { path: 'data/rooms', element: <RoomsPage /> },
              { path: 'data/classes', element: <ClassesPage /> },
              { path: 'data/courses', element: <CoursesPage /> },
              { path: 'data/lessons', element: <LessonsPage /> },
              { path: 'data/grid', element: <PeriodGridPage /> },
              { path: 'data/time-off', element: <TimeOffPage /> },
              { path: 'import', element: <ImportPage /> },
              { path: 'rules', element: <RulesPage /> },
              { path: 'generate', element: <GeneratePage /> },
              { path: 'jobs/:jobId/conflicts', element: <ConflictExplanationPage /> },
              { path: 'routines', element: <RoutinesPage /> },
              { path: 'routines/compare', element: <RoutineComparePage /> },
              { path: 'routines/:id', element: <RoutinePage /> },
              { path: 'repair', ...soon('SCR-25', 'Repair') },
              { path: 'repair/:jobId', ...soon('SCR-26', 'Repair result') },
              { path: 'users', element: <UsersPage /> },
              { path: 'settings', element: <SettingsPage /> },
              { path: 'activity', element: <ActivityPage /> },
            ],
          },
        ],
      },

      {
        path: '/teacher',
        element: <RequireRole role="teacher" />,
        children: [
          {
            element: <TeacherLayout />,
            children: [
              { index: true, ...soon('SCR-30', 'My routine') },
              { path: 'availability', ...soon('SCR-31', 'My availability') },
            ],
          },
        ],
      },

      // The component gallery is a tool for us, not a page of the app, so it is
      // added only when Vite is running in development.
      ...(import.meta.env.DEV ? [{ path: '/dev/components', element: <ComponentsPage /> }] : []),

      // Anything else: an address that does not exist.
      { path: '*', element: <NotFoundPage /> },
    ],
  },
]

