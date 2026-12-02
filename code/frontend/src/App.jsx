// Puts the app together: the router, the query cache and the toast area.
//
// Everything a page may need from the outside sits here, once, around the
// router, so no screen has to set any of it up again.

import { QueryClientProvider } from '@tanstack/react-query'
import { useState } from 'react'
import { RouterProvider, createBrowserRouter } from 'react-router-dom'

import { createQueryClient } from './api/queryClient.js'
import Toaster from './components/ui/Toaster.jsx'
import { routes } from './routes.jsx'

// The flags turn on the behaviour React Router 7 will have anyway. We use
// none of the parts they change, and without them every page prints six
// warnings in the console.
const router = createBrowserRouter(routes, {
  future: {
    v7_fetcherPersist: true,
    v7_normalizeFormMethod: true,
    v7_partialHydration: true,
    v7_relativeSplatPath: true,
    v7_skipActionErrorRevalidation: true,
  },
})

export default function App() {
  // Made once and kept: a new client on every drawing would empty the cache.
  const [queryClient] = useState(createQueryClient)

  return (
    <QueryClientProvider client={queryClient}>
      <RouterProvider router={router} />
      <Toaster />
    </QueryClientProvider>
  )
}
