// SCR-14 Courses.
//
// The same list pattern as the Teachers screen, with one extra: every row
// carries the colour its cards will have on the routine grid.

import { useState } from 'react'
import { BookOpen, Pencil, Plus, Trash2 } from 'lucide-react'
import { Link } from 'react-router-dom'

import CourseForm from './CourseForm.jsx'
import {
  useCourses,
  useCreateCourse,
  useDeleteCourse,
  useUpdateCourse,
} from '../../api/courses.js'
import Button from '../../components/ui/Button.jsx'
import ConfirmDialog from '../../components/ui/ConfirmDialog.jsx'
import EmptyState from '../../components/ui/EmptyState.jsx'
import FilterSelect from '../../components/ui/FilterSelect.jsx'
import IconButton from '../../components/ui/IconButton.jsx'
import ListPage from '../../components/ui/ListPage.jsx'
import Table from '../../components/ui/Table.jsx'
import { notify } from '../../components/ui/Toaster.jsx'
import { colourValues, courseColour } from '../../lib/colours.js'
import { COURSE_KINDS, kindLabel } from '../../lib/kinds.js'
import { useListQuery } from '../../lib/useListQuery.js'

const FILTERS = ['kind']

// The dot in the first column, in the colour the course's cards will have.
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

export default function CoursesPage() {
  const list = useListQuery({ filters: FILTERS, defaultSort: 'code' })
  const { data, isPending, isError, refetch } = useCourses(list.query)

  const create = useCreateCourse()
  const update = useUpdateCourse()
  const remove = useDeleteCourse()

  const [formFor, setFormFor] = useState(null)
  const [deleteFor, setDeleteFor] = useState(null)
  const [inUse, setInUse] = useState(null)

  const courses = data ? data.items : []
  const total = data ? data.total : undefined

  async function save(values) {
    if (formFor && formFor.id) {
      await update.mutateAsync({ id: formFor.id, ...values })
    } else {
      await create.mutateAsync(values)
    }
    notify.done('Course saved')
    setFormFor(null)
  }

  async function confirmDelete() {
    try {
      await remove.mutateAsync(deleteFor.id)
      notify.done('Course deleted')
      setDeleteFor(null)
      setInUse(null)
    } catch (error) {
      if (error.code === 'in_use') {
        setInUse(error.message)
        return
      }
      notify.problem(error.message)
    }
  }

  const columns = [
    { key: 'colour', title: '', className: 'w-10', render: (row) => <ColourDot course={row} /> },
    { key: 'code', title: 'Code', sortable: true, render: (row) => <span className="font-medium">{row.code}</span> },
    { key: 'title', title: 'Title', sortable: true, render: (row) => row.title ?? '—' },
    { key: 'kind', title: 'Kind', sortable: true, render: (row) => kindLabel(COURSE_KINDS, row.kind) },
    {
      key: 'lessons',
      title: 'Lessons',
      render: (row) => <span className="tabular text-muted">{row.lesson_count}</span>,
    },
    {
      key: 'actions',
      title: 'Actions',
      className: 'w-28',
      render: (row) => (
        <div className="flex items-center gap-1">
          <IconButton icon={Pencil} label="Edit" onClick={() => setFormFor(row)} />
          <IconButton
            icon={Trash2}
            label="Delete"
            onClick={() => {
              setInUse(null)
              setDeleteFor(row)
            }}
          />
        </div>
      ),
    },
  ]

  return (
    <>
      <ListPage
        title="Courses"
        count={total}
        primaryAction={
          <Button variant="primary" icon={Plus} onClick={() => setFormFor({})}>
            Add course
          </Button>
        }
        searchLabel="Search courses"
        searchValue={list.typed}
        onSearch={list.setTyped}
        filters={
          <FilterSelect
            label="Kind"
            value={list.filters.kind}
            onChange={(value) => list.setFilter('kind', value)}
            options={COURSE_KINDS}
          />
        }
        isFiltered={list.isFiltered}
        onClearFilters={list.clearFilters}
        isLoading={isPending}
        isError={isError}
        errorMessage="Could not load courses."
        onRetry={refetch}
        isEmpty={courses.length === 0}
        columnCount={columns.length}
        emptyState={
          <EmptyState
            icon={BookOpen}
            title="No courses yet."
            actions={
              <>
                <Button variant="primary" icon={Plus} onClick={() => setFormFor({})}>
                  Add course
                </Button>
                <Link to="/app/import">
                  <Button variant="secondary">Import data</Button>
                </Link>
              </>
            }
          />
        }
        pagination={{
          total: total ?? 0,
          page: list.page,
          pageSize: list.pageSize,
          onPage: list.setPage,
          onPageSize: list.setPageSize,
        }}
      >
        <Table
          caption="Courses"
          columns={columns}
          rows={courses}
          sort={list.sort}
          onSort={list.setSort}
        />
      </ListPage>

      <CourseForm
        open={Boolean(formFor)}
        course={formFor && formFor.id ? formFor : null}
        onClose={() => setFormFor(null)}
        onSave={save}
        saving={create.isPending || update.isPending}
      />

      {deleteFor && (
        <ConfirmDialog
          open
          onClose={() => {
            setDeleteFor(null)
            setInUse(null)
          }}
          onConfirm={confirmDelete}
          confirmLoading={remove.isPending}
          title={`Delete course ${deleteFor.code}?`}
          body={inUse ?? 'This cannot be undone.'}
          confirmLabel="Delete course"
        />
      )}
    </>
  )
}
