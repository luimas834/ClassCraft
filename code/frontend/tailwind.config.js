/** The design system of Part 7.1, written once so every screen uses it.
 *  Only these names may appear in a className; no hex colour in a component.
 */

import { courseColours } from './src/lib/colours.js'

// Turns the palette into course-0-bg, course-0-border, course-1-bg, … so a
// card can be painted with a class name instead of a style.
function courseColourTokens() {
  const tokens = {}
  courseColours.forEach((colour, index) => {
    tokens[`course-${index}-bg`] = colour.background
    tokens[`course-${index}-border`] = colour.border
  })
  return tokens
}

/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  // Light mode only, so no dark: variants are configured.
  theme: {
    extend: {
      colors: {
        'brand-600': '#29735C',
        'brand-700': '#1F5C49',
        'brand-50': '#E8F3EF',
        page: '#F8FAFC',
        surface: '#FFFFFF',
        border: '#E2E8F0',
        text: '#0F172A',
        muted: '#64748B',
        success: '#15803D',
        'success-bg': '#DCFCE7',
        warning: '#B45309',
        'warning-bg': '#FEF3C7',
        danger: '#B91C1C',
        'danger-bg': '#FEE2E2',
        info: '#1D4ED8',
        'info-bg': '#DBEAFE',
        ...courseColourTokens(),
      },
      fontFamily: {
        // Inter comes from @fontsource/inter, loaded in styles/index.css.
        sans: ['Inter', 'ui-sans-serif', 'system-ui', 'sans-serif'],
      },
      fontSize: {
        // The five sizes of Part 7.1 and nothing else.
        detail: ['12px', '16px'],
        body: ['14px', '20px'],
        section: ['16px', '24px'],
        title: ['20px', '28px'],
        public: ['24px', '32px'],
      },
      spacing: {
        // Fixed heights and widths the specification names in pixels.
        control: '36px',
        row: '44px',
        sidebar: '240px',
      },
      borderRadius: {
        // One corner radius for buttons, inputs, cards and dialogs.
        control: '8px',
      },
      ringWidth: {
        focus: '2px',
      },
    },
  },
  plugins: [],
}
