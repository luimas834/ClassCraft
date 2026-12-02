/** The design system of Part 7.1, written once so every screen uses it.
 *  Only these names may appear in a className; no hex colour in a component.
 */

// The twelve course card colours. A card uses a pastel background with a
// darker left border, so two courses next to each other stay apart.
export const courseColours = [
  { background: '#DBEAFE', border: '#3B82F6' },
  { background: '#DCFCE7', border: '#22C55E' },
  { background: '#FEF3C7', border: '#F59E0B' },
  { background: '#FFE4E6', border: '#F43F5E' },
  { background: '#EDE9FE', border: '#8B5CF6' },
  { background: '#CFFAFE', border: '#06B6D4' },
  { background: '#FFEDD5', border: '#F97316' },
  { background: '#ECFCCB', border: '#84CC16' },
  { background: '#FCE7F3', border: '#EC4899' },
  { background: '#CCFBF1', border: '#14B8A6' },
  { background: '#E0E7FF', border: '#6366F1' },
  { background: '#E7E5E4', border: '#78716C' },
]

// Turns the list above into course-0-bg, course-0-border, course-1-bg, …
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
