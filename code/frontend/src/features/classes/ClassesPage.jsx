// SCR-13 Classes.
//
// The list screen pattern, with one column the other data screens do not have:
// the divisions, drawn as chips, so the committee can see at a glance how a
// class is split without opening it.

import { useState } from 'react'
import { GraduationCap, Pencil, Plus, Trash2 } from 'lucide-react'
import { Link, useNavigate } from 'react-router-dom'

import ClassForm from './ClassForm.jsx'
import {
  useClasses,
  useCreateClass,
  useDeleteClass,
  useUpdateClass,
} from '../../api/classes.js'
import Button from '../../components/ui/Button.jsx'
import ConfirmDialog from '../../components/ui/ConfirmDialog.jsx'
import EmptyState from '../../components/ui/EmptyState.jsx'
import FilterSelect from '../../components/ui/FilterSelect.jsx'
import IconButton from '../../components/ui/IconButton.jsx'
import ListPage from '../../components/ui/ListPage.jsx'
import Table from '../../components/ui/Table.jsx'
import { notify } from '../../components/ui/Toaster.jsx'
import { CLASS_KINDS, kindLabel } from '../../lib/kinds.js'
import { useListQuery } from '../../lib/useListQuery.js'

const FILTERS = ['kind']

/** One division as the chips "1A | 1B". */
function DivisionChips({ divisions }) {
  if (divisions.length === 0) {
    return <span className="text-muted">—</span>
  }
  return (
    <div className="flex flex-wrap gap-1">
      {divisions.map((division) => (
        <span
          key={division.id}
          className="rounded-control border border-border bg-page px-1.5 py-0.5 text-detail text-text"
        >
          {division.groups.map((group) => group.name).join(' | ')}
        </span>
      ))}
    </div>
  )
}

export default function ClassesPage() {
  const list = useListQuery({ filters: FILTERS, defaultSort: 'code' })
  const { data, isPending, isError, refetch } = useClasses(list.query)
  const navigate = useNavigate()

  const createClass = useCreateClass()
  const updateClass = useUpdateClass()
  const removeClass = useDeleteClass()

  const [formFor, setFormFor] = useState(null)
  const [deleteFor, setDeleteFor] = useState(null)
  const [inUse, setInUse] = useState(null)

  const classes = data ? data.items : []
  const total = data ? data.total : undefined

  async function save(values) {
    if (formFor && formFor.id) {
      await updateClass.mutateAsync({ id: formFor.id, ...values })
    } else {
      await createClass.mutateAsync(values)
    }
    notify.done('Class saved')
    setFormFor(null)
  }

  async function confirmDelete() {
    try {
      await removeClass.mutateAsync(deleteFor.id)
      notify.done('Class deleted')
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
    {
      key: 'code',
      title: 'Code',
      sortable: true,
      render: (row) => <span className="font-medium">{row.code}</span>,
    },
    { key: 'name', title: 'Name', sortable: true },
    { key: 'kind', title: 'Kind', sortable: true, render: (row) => kindLabel(CLASS_KINDS, row.kind) },
    {
      key: 'size',
      title: 'Students',
      sortable: true,
      render: (row) => <span className="tabular">{row.size ?? '—'}</span>,
    },
    {
      key: 'divisions',
      title: 'Divisions',
      render: (row) => <DivisionChips divisions={row.divisions} />,
    },
    {
      key: 'lessons',
      title: 'Lessons',
      render: (row) => <span className="tabular text-muted">{row.lesson_count}</span>,
    },
    {
      key: 'actions',
      title: 'Actions',
      className: 'w-44',
      render: (row) => (
        <div className="flex items-center gap-1">
          <IconButton icon={Pencil} label="Edit" onClick={() => setFormFor(row)} />
          <Button variant="ghost" onClick={() => navigate(`/app/data/time-off?class=${row.id}`)}>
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
        title="Classes"
        count={total}
        primaryAction={
          <Button variant="primary" icon={Plus} onClick={() => setFormFor({})}>
            Add class
          </Button>
        }
        searchLabel="Search classes"
        searchValue={list.typed}
        onSearch={list.setTyped}
        filters={
          <FilterSelect
            label="Kind"
            value={list.filters.kind}
            onChange={(value) => list.setFilter('kind', value)}
            options={CLASS_KINDS}
          />
        }
        isFiltered={list.isFiltered}
        onClearFilters={list.clearFilters}
        isLoading={isPending}
        isError={isError}
        errorMessage="Could not load classes."
        onRetry={refetch}
        isEmpty={classes.length === 0}
        columnCount={columns.length}
        emptyState={
          <EmptyState
            icon={GraduationCap}
            title="No classes yet."
            actions={
              <>
                <Button variant="primary" icon={Plus} onClick={() => setFormFor({})}>
                  Add class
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
          caption="Classes"
          columns={columns}
          rows={classes}
          sort={list.sort}
          onSort={list.setSort}
        />
      </ListPage>

      <ClassForm
        open={Boolean(formFor)}
        klass={formFor && formFor.id ? formFor : null}
        onClose={() => setFormFor(null)}
        onSave={save}
        saving={createClass.isPending || updateClass.isPending}
      />

      {deleteFor && (
        <ConfirmDialog
          open
          onClose={() => {
            setDeleteFor(null)
            setInUse(null)
          }}
          onConfirm={confirmDelete}
          confirmLoading={removeClass.isPending}
          title={`Delete class ${deleteFor.code}?`}
          body={inUse ?? 'This cannot be undone.'}
          confirmLabel="Delete class"
        />
      )}
    </>
  )
}
