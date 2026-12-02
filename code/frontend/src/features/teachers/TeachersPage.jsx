// SCR-11 Teachers.
//
// The first screen built from the list pieces of IT-16: the table with search,
// filters, sorting and pages, the form in a dialog, and the question before a
// delete. Five more data screens follow the same shape.

import { useState } from 'react'
import { Pencil, Plus, Trash2, Users } from 'lucide-react'
import { Link, useNavigate } from 'react-router-dom'

import TeacherForm from './TeacherForm.jsx'
import {
  useCreateTeacher,
  useDeleteTeacher,
  useTeachers,
  useUpdateTeacher,
} from '../../api/teachers.js'
import Badge from '../../components/ui/Badge.jsx'
import Button from '../../components/ui/Button.jsx'
import ConfirmDialog from '../../components/ui/ConfirmDialog.jsx'
import EmptyState from '../../components/ui/EmptyState.jsx'
import FilterSelect from '../../components/ui/FilterSelect.jsx'
import IconButton from '../../components/ui/IconButton.jsx'
import ListPage from '../../components/ui/ListPage.jsx'
import Table from '../../components/ui/Table.jsx'
import { notify } from '../../components/ui/Toaster.jsx'
import { shortDate } from '../../lib/dates.js'
import { useListQuery } from '../../lib/useListQuery.js'

const FILTERS = ['is_external', 'is_active']

const TYPE_CHOICES = [
  { value: 'false', label: 'Full-time' },
  { value: 'true', label: 'External' },
]

const STATUS_CHOICES = [
  { value: 'true', label: 'Active' },
  { value: 'false', label: 'Inactive' },
]

export default function TeachersPage() {
  const list = useListQuery({ filters: FILTERS, defaultSort: 'code' })
  const { data, isPending, isError, refetch } = useTeachers(list.query)
  const navigate = useNavigate()

  const create = useCreateTeacher()
  const update = useUpdateTeacher()
  const remove = useDeleteTeacher()

  // Which dialog is open, and about whom.
  const [formFor, setFormFor] = useState(null)
  const [deleteFor, setDeleteFor] = useState(null)
  // Set when the server refuses a delete because lessons still use the teacher.
  const [inUse, setInUse] = useState(null)

  const teachers = data ? data.items : []
  const total = data ? data.total : undefined

  async function save(values) {
    if (formFor && formFor.id) {
      await update.mutateAsync({ id: formFor.id, ...values })
      notify.done('Teacher saved')
    } else {
      await create.mutateAsync(values)
      notify.done('Teacher saved')
    }
    setFormFor(null)
  }

  async function confirmDelete() {
    try {
      await remove.mutateAsync(deleteFor.id)
      notify.done('Teacher deleted')
      setDeleteFor(null)
      setInUse(null)
    } catch (error) {
      if (error.code === 'in_use') {
        // The dialog stays open and offers the way out the server suggests.
        setInUse(error.message)
        return
      }
      notify.problem(error.message)
    }
  }

  async function deactivateInstead() {
    await update.mutateAsync({ id: deleteFor.id, is_active: false })
    notify.done('Teacher saved')
    setDeleteFor(null)
    setInUse(null)
  }

  const columns = [
    { key: 'code', title: 'Code', sortable: true, render: (row) => <span className="font-medium">{row.code}</span> },
    { key: 'name', title: 'Name', sortable: true },
    { key: 'tag', title: 'Tag', sortable: true, render: (row) => row.tag ?? '—' },
    {
      key: 'type',
      title: 'Type',
      render: (row) =>
        row.is_external ? <Badge tone="info">External</Badge> : <span className="text-muted">Full-time</span>,
    },
    {
      key: 'lessons',
      title: 'Lessons',
      render: (row) => (
        <span className="tabular text-muted">
          {row.lesson_count} lessons · {row.periods_per_week} periods
        </span>
      ),
    },
    {
      key: 'time_off',
      title: 'Time off',
      render: (row) => {
        const when = shortDate(row.availability_submitted_at)
        return when ? `Submitted ${when}` : '—'
      },
    },
    {
      key: 'account',
      title: 'Account',
      render: (row) =>
        row.has_account ? (
          <Badge tone="success">Active</Badge>
        ) : (
          // SCR-27 opens with this teacher already chosen.
          <Link
            to={`/app/users?teacher=${row.id}`}
            className="text-brand-700 hover:underline"
          >
            Create account
          </Link>
        ),
    },
    {
      key: 'actions',
      title: 'Actions',
      className: 'w-40',
      render: (row) => (
        <div className="flex items-center gap-1">
          <IconButton icon={Pencil} label="Edit" onClick={() => setFormFor(row)} />
          <Button
            variant="ghost"
            onClick={() => navigate(`/app/data/time-off?teacher=${row.id}`)}
          >
            Time off
          </Button>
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
        title="Teachers"
        count={total}
        primaryAction={
          <Button variant="primary" icon={Plus} onClick={() => setFormFor({})}>
            Add teacher
          </Button>
        }
        searchLabel="Search teachers"
        searchValue={list.typed}
        onSearch={list.setTyped}
        filters={
          <>
            <FilterSelect
              label="Type"
              value={list.filters.is_external}
              onChange={(value) => list.setFilter('is_external', value)}
              options={TYPE_CHOICES}
            />
            <FilterSelect
              label="Status"
              value={list.filters.is_active}
              onChange={(value) => list.setFilter('is_active', value)}
              options={STATUS_CHOICES}
            />
          </>
        }
        isFiltered={list.isFiltered}
        onClearFilters={list.clearFilters}
        isLoading={isPending}
        isError={isError}
        errorMessage="Could not load teachers."
        onRetry={refetch}
        isEmpty={teachers.length === 0}
        columnCount={columns.length}
        emptyState={
          <EmptyState
            icon={Users}
            title="No teachers yet."
            actions={
              <>
                <Button variant="primary" icon={Plus} onClick={() => setFormFor({})}>
                  Add teacher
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
          caption="Teachers"
          columns={columns}
          rows={teachers}
          sort={list.sort}
          onSort={list.setSort}
        />
      </ListPage>

      <TeacherForm
        open={Boolean(formFor)}
        teacher={formFor && formFor.id ? formFor : null}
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
          title={`Delete teacher ${deleteFor.code}?`}
          // Before the attempt: the warning. After a refusal: what the server
          // said, plus the way out it suggests.
          body={inUse ?? 'This cannot be undone.'}
          confirmLabel="Delete teacher"
          extraAction={
            inUse ? (
              <Button variant="secondary" onClick={deactivateInstead}>
                Deactivate instead
              </Button>
            ) : null
          }
        />
      )}
    </>
  )
}
