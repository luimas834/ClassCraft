// The grid position class names, written out in full.
//
// Tailwind reads the source files looking for class names, so a name built at
// run time ("col-start-" + n) would never reach the stylesheet. Writing the
// twelve possibilities out is what makes the positions of layout.js work
// without a single inline style.

export const COLUMN_START = [
  '',
  'col-start-1',
  'col-start-2',
  'col-start-3',
  'col-start-4',
  'col-start-5',
  'col-start-6',
  'col-start-7',
  'col-start-8',
  'col-start-9',
  'col-start-10',
  'col-start-11',
  'col-start-12',
]

export const COLUMN_SPAN = [
  '',
  'col-span-1',
  'col-span-2',
  'col-span-3',
  'col-span-4',
  'col-span-5',
  'col-span-6',
]

export const ROW_START = [
  '',
  'row-start-1',
  'row-start-2',
  'row-start-3',
  'row-start-4',
  'row-start-5',
  'row-start-6',
  'row-start-7',
  'row-start-8',
  'row-start-9',
  'row-start-10',
  'row-start-11',
  'row-start-12',
]

export const ROW_SPAN = [
  '',
  'row-span-1',
  'row-span-2',
  'row-span-3',
  'row-span-4',
  'row-span-5',
  'row-span-6',
  'row-span-7',
  'row-span-8',
  'row-span-9',
  'row-span-10',
  'row-span-11',
  'row-span-12',
]

// How many columns a day row has. The IUT week has eight periods and one
// break, so twelve is room enough for every department we target.
export const COLUMNS_OF = [
  '',
  'grid-cols-1',
  'grid-cols-2',
  'grid-cols-3',
  'grid-cols-4',
  'grid-cols-5',
  'grid-cols-6',
  'grid-cols-7',
  'grid-cols-8',
  'grid-cols-9',
  'grid-cols-10',
  'grid-cols-11',
  'grid-cols-12',
]

// A day row is always twelve rows deep (LANE_ROWS in layout.js), so a cell
// split in two, three or four lands on whole rows.
export const LANE_ROWS_CLASS = 'grid-rows-12'

// The twelve course colours, as the pairs of class names a card is painted
// with. The values themselves live in lib/colours.js and tailwind.config.js.
export const COURSE_CLASSES = [
  'bg-course-0-bg border-l-course-0-border',
  'bg-course-1-bg border-l-course-1-border',
  'bg-course-2-bg border-l-course-2-border',
  'bg-course-3-bg border-l-course-3-border',
  'bg-course-4-bg border-l-course-4-border',
  'bg-course-5-bg border-l-course-5-border',
  'bg-course-6-bg border-l-course-6-border',
  'bg-course-7-bg border-l-course-7-border',
  'bg-course-8-bg border-l-course-8-border',
  'bg-course-9-bg border-l-course-9-border',
  'bg-course-10-bg border-l-course-10-border',
  'bg-course-11-bg border-l-course-11-border',
]
