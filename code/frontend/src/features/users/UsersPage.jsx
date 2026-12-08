// SCR-27 Users.
//
// The only way an account comes into existence. Built from the list pieces of
// IT-16, with three dialogs of its own: the temporary password, the bulk
// flow, and the questions before a reset or a deactivation.
//
// Two row actions are deliberately dead in places. Nobody may deactivate
// their own account, because they would lock themselves out mid-task, and the
// last active committee account may not be deactivated either, because then
// nobody could ever create one again. Both say why in a tooltip rather than
// failing after the click.

import { useEffect, useState } from 'react'
import { KeyRound, Pencil, Plus, UserPlus } from 'lucide-react'
import { useSearchParams } from 'react-router-dom'

import BulkAccountsDialog from './BulkAccountsDialog.jsx'
import TemporaryPasswordDialog from './TemporaryPasswordDialog.jsx'
import UserForm from './UserForm.jsx'
import { useTeachers } from '../../api/teachers.js'
import {
  useCreateTeacherAccounts,
  useCreateUser,
  useResetPassword,
  useUpdateUser,
  useUsers,
} from '../../api/users.js'
import { useAuth } from '../../auth/AuthProvider.jsx'
import Badge from '../../components/ui/Badge.jsx'
import Button from '../../components/ui/Button.jsx'
import ConfirmDialog from '../../components/ui/ConfirmDialog.jsx'
import FilterSelect from '../../components/ui/FilterSelect.jsx'
import IconButton from '../../components/ui/IconButton.jsx'
import ListPage from '../../components/ui/ListPage.jsx'
import Table from '../../components/ui/Table.jsx'
import { notify } from '../../components/ui/Toaster.jsx'
import Tooltip from '../../components/ui/Tooltip.jsx'
import { shortDate } from '../../lib/dates.js'
import { useListQuery } from '../../lib/useListQuery.js'

const FILTERS = ['role', 'is_active']

const ROLE_CHOICES = [
  { value: 'committee', label: 'Committee' },
  { value: 'teacher', label: 'Teacher' },
]

const STATUS_CHOICES = [
  { value: 'true', label: 'Active' },
  { value: 'false', label: 'Deactivated' },
]

const OWN_ACCOUNT = 'You cannot deactivate your own account'
const LAST_COMMITTEE = 'At least one committee account must stay active'

export default function UsersPage() {
  const list = useListQuery({ filters: FILTERS, defaultSort: 'full_name' })
  const { data, isPending, isError, refetch } = useUsers(list.query)
  const { user: me } = useAuth()

  // The Teachers screen links here with a teacher already chosen, and the
  // form needs the whole list anyway to offer the ones without an account.
  const [searchParams, setSearchParams] = useSearchParams()
  const chosenTeacherId = searchParams.get('teacher')
  const teachers = useTeachers({ page: 1, page_size: 200, is_active: 'true' })

  const create = useCreateUser()
  const update = useUpdateUser()
  const reset = useResetPassword()
  const bulk = useCreateTeacherAccounts()

  const [formFor, setFormFor] = useState(null)
  const [resetFor, setResetFor] = useState(null)
  const [deactivateFor, setDeactivateFor] = useState(null)
  // The one temporary password on screen, and the bulk result. Both are held
  // here and nowhere else, and both go when their dialog closes.
  const [shown, setShown] = useState(null)
  const [bulkOpen, setBulkOpen] = useState(false)
  const [bulkResult, setBulkResult] = useState(null)

  const users = data ? data.items : []
  const total = data ? data.total : undefined

  const withoutAccount = (teachers.data ? teachers.data.items : []).filter(
    (one) => !one.has_account,
  )
  const eligible = withoutAccount.filter((one) => one.email)

  // Arriving from the Teachers screen opens the form at once; the link is
  // then dropped so a reload does not open it again.
  useEffect(() => {
    if (!chosenTeacherId) {
      return
    }
    setFormFor({})
  }, [chosenTeacherId])

  function closeForm() {
    setFormFor(null)
    if (chosenTeacherId) {
      const next = new URLSearchParams(searchParams)
      next.delete('teacher')
      setSearchParams(next, { replace: true })
    }
  }

  async function save(values) {
    if (formFor && formFor.id) {
      await update.mutateAsync({ id: formFor.id, ...values })
      notify.done('User saved')
      closeForm()
      return
    }
    const created = await create.mutateAsync(values)
    closeForm()
    setShown({ email: created.user.email, password: created.temporary_password })
  }

  async function confirmReset() {
    try {
      const answer = await reset.mutateAsync(resetFor.id)
      setResetFor(null)
      setShown({ email: resetFor.email, password: answer.temporary_password })
    } catch (error) {
      notify.problem(error.message)
    }
  }

  async function confirmDeactivate() {
    try {
      await update.mutateAsync({ id: deactivateFor.id, is_active: false })
      notify.done('User saved')
      setDeactivateFor(null)
    } catch (error) {
      notify.problem(error.message)
    }
  }

  async function runBulk() {
    try {
      const answer = await bulk.mutateAsync({ all_with_email: true })
      setBulkResult(answer)
    } catch (error) {
      notify.problem(error.message)
      setBulkOpen(false)
    }
  }

  function closeBulk() {
    setBulkOpen(false)
    setBulkResult(null)
  }

  const activeCommittee = users.filter((one) => one.role === 'committee' && one.is_active).length

  function whyDeactivateIsDead(row) {
    if (me && row.id === me.id) {
      return OWN_ACCOUNT
    }
    if (row.role === 'committee' && row.is_active && activeCommittee <= 1) {
      return LAST_COMMITTEE
    }
    return null
  }

  const columns = [
    {
      key: 'full_name',
      title: 'Name',
      sortable: true,
      render: (row) => <span className="font-medium">{row.full_name}</span>,
    },
    { key: 'email', title: 'Email', sortable: true },
    {
      key: 'role',
      title: 'Role',
      render: (row) => (row.role === 'committee' ? 'Committee' : 'Teacher'),
    },
    {
      key: 'teacher',
      title: 'Teacher',
      render: (row) => (row.teacher ? row.teacher.code : '—'),
    },
    {
      key: 'status',
      title: 'Status',
      render: (row) => {
        if (!row.is_active) {
          return <Badge tone="neutral">Deactivated</Badge>
        }
        // A password the committee has seen but the user has not replaced is
        // worth saying out loud: that account is not really theirs yet.
        if (row.must_change_password) {
          return <Badge tone="warning">Temporary password</Badge>
        }
        return <Badge tone="success">Active</Badge>
      },
    },
    {
      key: 'last_login_at',
      title: 'Last sign-in',
      render: (row) => shortDate(row.last_login_at) ?? 'Never',
    },
    {
      key: 'actions',
      title: 'Actions',
      className: 'w-56',
      render: (row) => {
        const dead = whyDeactivateIsDead(row)
        return (
          <div className="flex items-center gap-1">
            <IconButton icon={Pencil} label="Edit" onClick={() => setFormFor(row)} />
            <IconButton
              icon={KeyRound}
              label="Reset password"
              onClick={() => setResetFor(row)}
            />
            {row.is_active ? (
              <Tooltip text={dead}>
                <Button
                  variant="ghost"
                  disabled={Boolean(dead)}
                  onClick={() => setDeactivateFor(row)}
                >
                  Deactivate
                </Button>
              </Tooltip>
            ) : (
              <Button
                variant="ghost"
                onClick={async () => {
                  await update.mutateAsync({ id: row.id, is_active: true })
                  notify.done('User saved')
                }}
              >
                Reactivate
              </Button>
            )}
          </div>
        )
      },
    },
  ]

  return (
    <>
      <ListPage
        title="Users"
        count={total}
        primaryAction={
          <>
            <Tooltip
              text={
                eligible.length === 0 ? 'No teacher has an email address and no account' : null
              }
            >
              <Button
                variant="secondary"
                icon={UserPlus}
                disabled={eligible.length === 0}
                onClick={() => setBulkOpen(true)}
              >
                Create accounts for all teachers
              </Button>
            </Tooltip>
            <Button variant="primary" icon={Plus} onClick={() => setFormFor({})}>
              Add user
            </Button>
          </>
        }
        searchLabel="Search users"
        searchValue={list.typed}
        onSearch={list.setTyped}
        filters={
          <>
            <FilterSelect
              label="Role"
              value={list.filters.role}
              onChange={(value) => list.setFilter('role', value)}
              options={ROLE_CHOICES}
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
        errorMessage="Could not load users."
        onRetry={refetch}
        // There is always at least the signed-in account, so an empty table
        // can only mean the filters hid everything.
        isEmpty={users.length === 0}
        columnCount={columns.length}
        pagination={{
          total: total ?? 0,
          page: list.page,
          pageSize: list.pageSize,
          onPage: list.setPage,
          onPageSize: list.setPageSize,
        }}
      >
        <Table
          caption="Users"
          columns={columns}
          rows={users}
          sort={list.sort}
          onSort={list.setSort}
        />
      </ListPage>

      <UserForm
        open={Boolean(formFor)}
        user={formFor && formFor.id ? formFor : null}
        teachers={withoutAccount}
        chosenTeacherId={chosenTeacherId}
        onClose={closeForm}
        onSave={save}
        saving={create.isPending || update.isPending}
      />

      <TemporaryPasswordDialog
        open={Boolean(shown)}
        email={shown ? shown.email : ''}
        password={shown ? shown.password : ''}
        onClose={() => setShown(null)}
      />

      {bulkOpen && (
        <BulkAccountsDialog
          open
          eligibleCount={eligible.length}
          result={bulkResult}
          running={bulk.isPending}
          onConfirm={runBulk}
          onClose={closeBulk}
        />
      )}

      {resetFor && (
        <ConfirmDialog
          open
          onClose={() => setResetFor(null)}
          onConfirm={confirmReset}
          confirmLoading={reset.isPending}
          title={`Reset the password of ${resetFor.full_name}?`}
          body="Their current password will stop working."
          confirmLabel="Reset password"
        />
      )}

      {deactivateFor && (
        <ConfirmDialog
          open
          onClose={() => setDeactivateFor(null)}
          onConfirm={confirmDeactivate}
          confirmLoading={update.isPending}
          title={`Deactivate ${deactivateFor.full_name}?`}
          body="They will not be able to sign in. Nothing is deleted."
          confirmLabel="Deactivate"
        />
      )}
    </>
  )
}
