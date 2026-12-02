// Draws the whole app at one address, the way the browser would.
//
// Tests use this instead of rendering a page on its own, so the guards, the
// layouts and the router are part of what is being checked.
//
// The app itself uses createBrowserRouter. Here the same route list is given to
// a MemoryRouter, which keeps the address in a variable instead of the real
// bar. A data router builds a Request object for every navigation, and jsdom
// and Node disagree about what an AbortSignal is, so that combination cannot
// navigate inside a test.

import { QueryClientProvider } from '@tanstack/react-query'
import { render } from '@testing-library/react'
import { MemoryRouter, useLocation, useRoutes } from 'react-router-dom'

import { createQueryClient } from '../api/queryClient.js'
import Toaster from '../components/ui/Toaster.jsx'
import { routes } from '../routes.jsx'

export function renderApp(address = '/') {
  const queryClient = createQueryClient()
  // Where the app is now, so a test can check that a guard moved it.
  const place = { pathname: address.split('?')[0], search: '' }

  function Watcher() {
    const location = useLocation()
    place.pathname = location.pathname
    place.search = location.search
    return null
  }

  function Pages() {
    return useRoutes(routes)
  }

  render(
    <QueryClientProvider client={queryClient}>
      <MemoryRouter initialEntries={[address]}>
        <Watcher />
        <Pages />
      </MemoryRouter>
      <Toaster />
    </QueryClientProvider>,
  )

  return { place, queryClient }
}
