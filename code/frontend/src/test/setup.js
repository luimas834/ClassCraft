// Runs once before the frontend tests.
// It adds the extra checks of jest-dom, such as toBeInTheDocument, and empties
// the pretend page after every test so one test cannot affect the next one.

import '@testing-library/jest-dom/vitest'
import { cleanup } from '@testing-library/react'
import { afterEach } from 'vitest'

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
