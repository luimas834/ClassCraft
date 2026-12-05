// SCR-15 Lessons.
//
// The screen the committee uses most. A lesson is saved in one request, but
// the slot a card is pinned to has its own endpoint, so saving a lesson with
// fixed times is two steps: write the lesson, then tell each card where it
// sits. That is what applySlots below does.

import { useState } from 'react'
import { BookOpen, Copy, Pencil, Pin, Plus, Trash2 } from 'lucide-react'
import { Link } from 'react-router-dom'

import LessonForm from './LessonForm.jsx'
import {
  useConfirmLesson,
  useCreateLesson,
  useDeleteLesson,
  useFixCard,
  useLessons,
  useUnfixCard,
  useUpdateLesson,
} from '../../api/lessons.js'
import { useAllClasses } from '../../api/classes.js'
import { useCourses, useCreateCourse } from '../../api/courses.js'
import { useGrid } from '../../api/grid.js'
import { useRoomGroups, useRooms } from '../../api/rooms.js'
import { useTeachers } from '../../api/teachers.js'
import Badge from '../../components/ui/Badge.jsx'
import Button from '../../components/ui/Button.jsx'
import ConfirmDialog from '../../components/ui/ConfirmDialog.jsx'
import EmptyState from '../../components/ui/EmptyState.jsx'
import FilterSelect from '../../components/ui/FilterSelect.jsx'
import IconButton from '../../components/ui/IconButton.jsx'
import ListPage from '../../components/ui/ListPage.jsx'
import Switch from '../../components/ui/Switch.jsx'
import Table from '../../components/ui/Table.jsx'
import { notify } from '../../components/ui/Toaster.jsx'
import CourseForm from '../courses/CourseForm.jsx'
import { colourValues, courseColour } from '../../lib/colours.js'
import { WEEK_PATTERNS, kindLabel } from '../../lib/kinds.js'
import { useListQuery } from '../../lib/useListQuery.js'

const FILTERS = ['class_id', 'teacher_id', 'course_id', 'room_group_id', 'needs_confirmation']

export const EMPTY_TITLE = 'No lessons yet.'
export const EMPTY_BODY =
  'A lesson says which teacher teaches which course to which class.'

/** "Reduce to 1 per week? 2 placed cards will be removed from draft routines." */
export function reduceMessage(perWeek, removed) {
  return `Reduce to ${perWeek} per week? ${removed} placed cards will be removed from draft routines.`
}

/** "Delete this lesson? Its 3 cards will be removed from 1 draft routines." */
export function deleteMessage(cards, drafts) {
  return (
    `Delete this lesson? Its ${cards} cards will be removed from ${drafts} draft routines. ` +
    'Published routines keep their copy.'
  )
}

// The dot in the first column, in the colour this course's cards will have.
// The colour comes from the data, so it is one of the few places Part 7.1
// allows a style instead of a class name.
function ColourDot({ course }) {
  const colour = colourValues(courseColour(course))
  return (
    <span
      aria-hidden="true"
      className="inline-block h-4 w-4 rounded border-l-4"
      style={{ backgroundColor: colour.background, borderLeftColor: colour.border }}
    />
  )
}

/** What the Room column says for each of the three ways of needing a room. */
function roomText(lesson) {
  if (lesson.room_mode === 'group') {
    return `Any ${lesson.room_group_name}`
  }
  if (lesson.room_mode === 'fixed') {
    return lesson.fixed_room_name
  }
  return 'No room'
}

export default function LessonsPage() {
  const list = useListQuery({ filters: FILTERS })
  const { data, isPending, isError, refetch } = useLessons(list.query)

  const coursesQuery = useCourses({ page_size: 100 })
  const classesQuery = useAllClasses()
  const teachersQuery = useTeachers({ page_size: 100 })
  const groupsQuery = useRoomGroups()
  const roomsQuery = useRooms({ page_size: 200 })
  const gridQuery = useGrid()

  const createLesson = useCreateLesson()
  const updateLesson = useUpdateLesson()
  const removeLesson = useDeleteLesson()
  const confirmLesson = useConfirmLesson()
  const fixCard = useFixCard()
  const unfixCard = useUnfixCard()
  const createCourse = useCreateCourse()

  const [formFor, setFormFor] = useState(null)
  const [duplicating, setDuplicating] = useState(false)
  const [deleteFor, setDeleteFor] = useState(null)
  const [courseFormOpen, setCourseFormOpen] = useState(false)
  // Held back until the committee agrees to lose the cards.
  const [reduceFor, setReduceFor] = useState(null)

  const lessons = data ? data.items : []
  const total = data ? data.total : undefined
  const cardsPerWeek = data ? data.cards_per_week : undefined

  const courses = coursesQuery.data ? coursesQuery.data.items : []
  const classes = classesQuery.data ?? []
  const teachers = teachersQuery.data ? teachersQuery.data.items : []
  const groups = groupsQuery.data ?? []
  const rooms = roomsQuery.data ? roomsQuery.data.items : []
  const days = gridQuery.data ? gridQuery.data.days : []
  const periods = gridQuery.data ? gridQuery.data.periods : []

  /** Pin or unpin each card of a saved lesson, one request per change. */
  async function applySlots(saved, slots) {
    await Promise.all(
      saved.cards.map((card, index) => {
        const wanted = slots[index]
        if (!wanted || !wanted.fixed_day_id || !wanted.fixed_period_id) {
          // Nothing wanted here: remove a pin if the card still carries one.
          return card.fixed_day_id ? unfixCard.mutateAsync(card.id) : null
        }
        return fixCard.mutateAsync({
          cardId: card.id,
          day_id: Number(wanted.fixed_day_id),
          period_id: Number(wanted.fixed_period_id),
          reason: wanted.fixed_reason ?? 'committee',
        })
      }),
    )
  }

  async function reallySave({ slots, ...body }) {
    const editing = formFor && formFor.id && !duplicating
    const saved = editing
      ? await updateLesson.mutateAsync({ id: formFor.id, ...body })
      : await createLesson.mutateAsync(body)

    await applySlots(saved, slots)
    notify.done('Lesson saved')
    setFormFor(null)
    setDuplicating(false)
    setReduceFor(null)
  }

  async function save(values) {
    const editing = formFor && formFor.id && !duplicating
    const losing = editing ? formFor.per_week - values.per_week : 0
    if (losing > 0) {
      // Ask before the cards go, as SCR-15 requires.
      setReduceFor({ values, removed: losing })
      return
    }
    await reallySave(values)
  }

  async function confirmDelete() {
    try {
      await removeLesson.mutateAsync(deleteFor.id)
      notify.done('Lesson deleted')
      setDeleteFor(null)
    } catch (error) {
      notify.problem(error.message)
    }
  }

  async function markConfirmed(id) {
    await confirmLesson.mutateAsync(id)
    notify.done('Lesson confirmed')
    setFormFor(null)
  }

  const columns = [
    {
      key: 'course',
      title: 'Course',
      render: (row) => (
        <span className="flex items-center gap-2">
          <ColourDot course={row.course} />
          <span className="font-medium">{row.course.code}</span>
        </span>
      ),
    },
    {
      key: 'for',
      title: 'For',
      render: (row) => (
        <span className="flex flex-wrap gap-1">
          {row.audiences.map((audience) => (
            <span
              key={`${audience.class_id}-${audience.group_id ?? 'all'}`}
              className="rounded-control border border-border bg-page px-1.5 py-0.5 text-detail"
            >
              {audience.class_code}
              {audience.group_name ? ` · ${audience.group_name}` : ''}
            </span>
          ))}
        </span>
      ),
    },
    {
      key: 'teachers',
      title: 'Teachers',
      render: (row) =>
        row.teachers.length ? (
          row.teachers.map((teacher) => teacher.code).join(', ')
        ) : (
          <span className="text-muted">—</span>
        ),
    },
    {
      key: 'length',
      title: 'Length',
      render: (row) => (
        <span className="tabular">
          {row.length_periods} periods × {row.per_week} per week
        </span>
      ),
    },
    {
      key: 'weeks',
      title: 'Weeks',
      render: (row) => kindLabel(WEEK_PATTERNS, row.week_pattern),
    },
    { key: 'room', title: 'Room', render: (row) => roomText(row) },
    {
      key: 'marks',
      title: 'Marks',
      render: (row) => (
        <span className="flex items-center gap-1">
          {row.cards.some((card) => card.fixed_day_id) && (
            <Pin className="h-4 w-4 text-muted" aria-label="Has a fixed slot" />
          )}
          {row.needs_confirmation && <Badge tone="warning">?</Badge>}
        </span>
      ),
    },
    {
      key: 'actions',
      title: 'Actions',
      className: 'w-32',
      render: (row) => (
        <div className="flex items-center gap-1">
          <IconButton
            icon={Pencil}
            label="Edit"
            onClick={() => {
              setDuplicating(false)
              setFormFor(row)
            }}
          />
          <IconButton
            icon={Copy}
            label="Duplicate"
            onClick={() => {
              setDuplicating(true)
              setFormFor(row)
            }}
          />
          <IconButton icon={Trash2} label="Delete" onClick={() => setDeleteFor(row)} />
        </div>
      ),
    },
  ]

  const title =
    cardsPerWeek === undefined ? 'Lessons' : `Lessons · ${cardsPerWeek} cards per week`

  return (
    <>
      <ListPage
        title={title}
        count={total}
        primaryAction={
          <>
            <Link to="/app/import">
              <Button variant="secondary">Import</Button>
            </Link>
            <Button
              variant="primary"
              icon={Plus}
              onClick={() => {
                setDuplicating(false)
                setFormFor({})
              }}
            >
              Add lesson
            </Button>
          </>
        }
        searchLabel="Search lessons"
        searchValue={list.typed}
        onSearch={list.setTyped}
        filters={
          <>
            <FilterSelect
              label="Class"
              value={list.filters.class_id}
              onChange={(value) => list.setFilter('class_id', value)}
              options={classes.map((item) => ({ value: String(item.id), label: item.code }))}
            />
            <FilterSelect
              label="Teacher"
              value={list.filters.teacher_id}
              onChange={(value) => list.setFilter('teacher_id', value)}
              options={teachers.map((item) => ({ value: String(item.id), label: item.code }))}
            />
            <FilterSelect
              label="Course"
              value={list.filters.course_id}
              onChange={(value) => list.setFilter('course_id', value)}
              options={courses.map((item) => ({ value: String(item.id), label: item.code }))}
            />
            <FilterSelect
              label="Room group"
              value={list.filters.room_group_id}
              onChange={(value) => list.setFilter('room_group_id', value)}
              options={groups.map((item) => ({ value: String(item.id), label: item.name }))}
            />
            <Switch
              label="Needs confirmation"
              checked={list.filters.needs_confirmation === 'true'}
              onChange={(on) => list.setFilter('needs_confirmation', on ? 'true' : null)}
            />
          </>
        }
        isFiltered={list.isFiltered}
        onClearFilters={list.clearFilters}
        isLoading={isPending}
        isError={isError}
        errorMessage="Could not load lessons."
        onRetry={refetch}
        isEmpty={lessons.length === 0}
        columnCount={columns.length}
        emptyState={
          <EmptyState
            icon={BookOpen}
            title={EMPTY_TITLE}
            actions={
              <>
                <Button
                  variant="primary"
                  icon={Plus}
                  onClick={() => {
                    setDuplicating(false)
                    setFormFor({})
                  }}
                >
                  Add lesson
                </Button>
                <Link to="/app/import">
                  <Button variant="secondary">Import data</Button>
                </Link>
              </>
            }
          >
            {EMPTY_BODY}
          </EmptyState>
        }
        pagination={{
          total: total ?? 0,
          page: list.page,
          pageSize: list.pageSize,
          onPage: list.setPage,
          onPageSize: list.setPageSize,
        }}
      >
        <Table caption="Lessons" columns={columns} rows={lessons} />
      </ListPage>

      <LessonForm
        open={Boolean(formFor)}
        lesson={formFor && formFor.id ? formFor : null}
        duplicating={duplicating}
        courses={courses}
        classes={classes}
        teachers={teachers}
        groups={groups}
        rooms={rooms}
        days={days}
        periods={periods}
        onClose={() => {
          setFormFor(null)
          setDuplicating(false)
        }}
        onSave={save}
        onConfirm={markConfirmed}
        onAddCourse={() => setCourseFormOpen(true)}
        saving={createLesson.isPending || updateLesson.isPending}
      />

      {reduceFor && (
        <ConfirmDialog
          open
          onClose={() => setReduceFor(null)}
          onConfirm={() => reallySave(reduceFor.values)}
          title="Fewer times per week"
          body={reduceMessage(reduceFor.values.per_week, reduceFor.removed)}
          confirmLabel="Reduce"
        />
      )}

      {deleteFor && (
        <ConfirmDialog
          open
          onClose={() => setDeleteFor(null)}
          onConfirm={confirmDelete}
          confirmLoading={removeLesson.isPending}
          title="Delete this lesson?"
          body={deleteMessage(deleteFor.cards.length, 0)}
          confirmLabel="Delete lesson"
        />
      )}

      <CourseForm
        open={courseFormOpen}
        course={null}
        onClose={() => setCourseFormOpen(false)}
        onSave={async (values) => {
          await createCourse.mutateAsync(values)
          notify.done('Course saved')
          setCourseFormOpen(false)
        }}
        saving={createCourse.isPending}
      />
    </>
  )
}
