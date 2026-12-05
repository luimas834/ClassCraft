// Runs once before the frontend tests.
// It adds the extra checks of jest-dom, such as toBeInTheDocument, and empties
// the pretend page after every test so one test cannot affect the next one.

import '@testing-library/jest-dom/vitest'
import { cleanup, configure } from '@testing-library/react'
import { afterEach } from 'vitest'

// findBy… waits one second by default. A screen that draws after two requests
// needs longer than that when several test files are running at once on a
// laptop, which showed up as tests that passed alone and failed together.
// Waiting longer changes no assertion; it only stops the clock deciding them.
configure({ asyncUtilTimeout: 5000 })

// jsdom is a small pretend browser and leaves out a few things that Headless
// UI asks for. Without these, opening a dialog in a test throws.
if (!globalThis.ResizeObserver) {
  globalThis.ResizeObserver = class {
    observe() {}
    unobserve() {}
    disconnect() {}
  }
}

if (!globalThis.matchMedia) {
  globalThis.matchMedia = (query) => ({
    matches: false,
    media: query,
    addEventListener() {},
    removeEventListener() {},
    addListener() {},
    removeListener() {},
    dispatchEvent: () => false,
  })
}

afterEach(() => {
  cleanup()
})
