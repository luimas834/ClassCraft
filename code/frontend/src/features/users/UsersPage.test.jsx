import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { installBackend, pageOf, someone } from '../../test/backend.js'
import { renderApp } from '../../test/renderApp.jsx'

afterEach(() => {
  vi.unstubAllGlobals()
})

const ME = {
  id: 1,
  email: 'committee@example.test',
  full_name: 'Routine Committee',
  role: 'committee',
  teacher: null,
  is_active: true,
  must_change_password: false,
  last_login_at: '2026-12-01T09:00:00Z',
}

const OTHER_COMMITTEE = {
  id: 2,
  email: 'second@example.test',
  full_name: 'Second Member',
  role: 'committee',
  teacher: null,
  is_active: true,
  must_change_password: false,
  last_login_at: null,
}

const TEACHER_ACCOUNT = {
  id: 3,
  email: 'aa@example.test',
  full_name: 'Ajwad Abrar',
  role: 'teacher',
  teacher: { id: 7, code: 'AA', name: 'Ajwad Abrar' },
  is_active: true,
  must_change_password: true,
  last_login_at: null,
}

const WITHOUT_ACCOUNT = {
  id: 8,
  code: 'BB',
  name: 'Bushra Bashir',
  email: 'bb@example.test',
  is_active: true,
  has_account: false,
}

const NO_EMAIL = {
  id: 9,
  code: 'CC',
  name: 'Chowdhury Chy',
  email: null,
  is_active: true,
  has_account: false,
}

// The app shell prints the signed-in person's name too, and the table has a
// Role column, so every query below is scoped to the table or the dialog it
// is really about.
const table = () => screen.getByRole('table')
const dialog = () => screen.getByRole('dialog')

async function tableLoaded() {
  return waitFor(() => table())
}


function open(handlers = {}, address = '/app/users') {
  const calls = installBackend({
    'GET /auth/me': { status: 200, body: someone() },
    'GET /users': { status: 200, body: pageOf([ME, TEACHER_ACCOUNT]) },
    'GET /teachers': { status: 200, body: pageOf([WITHOUT_ACCOUNT, NO_EMAIL]) },
    ...handlers,
  })
  const view = renderApp(address)
  return { ...view, calls }
}

describe('SCR-27 Users', () => {
  it('shows the rows, the count and what each account is', async () => {
    open()

    expect(await screen.findByRole('heading', { name: 'Users (2)' })).toBeInTheDocument()
    await tableLoaded()

    const rows = within(table())
    expect(rows.getByText('Routine Committee')).toBeInTheDocument()
    expect(rows.getByText('Committee')).toBeInTheDocument()
    // The teacher account is tied to a teacher record, so its code is shown.
    expect(rows.getByText('AA')).toBeInTheDocument()
    // It has a password the committee has seen but the teacher has not changed.
    expect(rows.getByText('Temporary password')).toBeInTheDocument()
    expect(rows.getByText('Never')).toBeInTheDocument()
  })

  it('asks for a teacher only when the role is Teacher', async () => {
    open()

    await userEvent.click(await screen.findByRole('button', { name: 'Add user' }))

    const form = within(dialog())
    // A committee account belongs to nobody in particular.
    expect(form.queryByLabelText(/Teacher/)).not.toBeInTheDocument()

    await userEvent.selectOptions(form.getByLabelText(/Role/), 'teacher')

    expect(form.getByLabelText(/Teacher/)).toBeInTheDocument()
  })

  it('offers only the teachers who have no account, and fills in their details', async () => {
    open()

    await userEvent.click(await screen.findByRole('button', { name: 'Add user' }))
    const form = within(dialog())
    await userEvent.selectOptions(form.getByLabelText(/Role/), 'teacher')

    const picker = form.getByLabelText(/Teacher/)
    expect(picker).toHaveTextContent('BB — Bushra Bashir')
    expect(picker).toHaveTextContent('CC — Chowdhury Chy')

    await userEvent.selectOptions(picker, '8')

    // Choosing a teacher fills the name and email from the teacher record.
    expect(form.getByLabelText(/Full name/)).toHaveValue('Bushra Bashir')
    expect(form.getByLabelText(/Email/)).toHaveValue('bb@example.test')
  })

  it('shows the temporary password once after a create, and forgets it on Done', async () => {
    const { calls } = open({
      'POST /users': {
        status: 201,
        body: {
          user: { ...WITHOUT_ACCOUNT, email: 'bb@example.test' },
          temporary_password: 'Tiger-Lamp-4821',
        },
      },
    })

    await userEvent.click(await screen.findByRole('button', { name: 'Add user' }))
    const form = within(dialog())
    await userEvent.selectOptions(form.getByLabelText(/Role/), 'teacher')
    await userEvent.selectOptions(form.getByLabelText(/Teacher/), '8')
    await userEvent.click(screen.getByRole('button', { name: 'Save' }))

    expect(await screen.findByText('Tiger-Lamp-4821')).toBeInTheDocument()
    expect(screen.getByText(/shown only once/)).toBeInTheDocument()
    expect(calls.some((call) => call.method === 'POST' && call.path === '/users')).toBe(true)

    await userEvent.click(screen.getByRole('button', { name: 'Done' }))

    // Nothing asks the server for it again, and it is nowhere on the screen.
    await waitFor(() => {
      expect(screen.queryByText('Tiger-Lamp-4821')).not.toBeInTheDocument()
    })
  })

  it('puts a duplicate email message under the email box', async () => {
    open({
      'POST /users': {
        status: 409,
        body: {
          error: { code: 'conflict', message: 'This email already has an account.' },
        },
      },
    })

    await userEvent.click(await screen.findByRole('button', { name: 'Add user' }))
    const form = within(dialog())
    await userEvent.type(form.getByLabelText(/Full name/), 'New Person')
    await userEvent.type(form.getByLabelText(/Email/), 'taken@example.test')
    await userEvent.click(screen.getByRole('button', { name: 'Save' }))

    expect(await screen.findByText('This email already has an account.')).toBeInTheDocument()
  })

  it('will not let you deactivate your own account', async () => {
    open({ 'GET /users': { status: 200, body: pageOf([ME, OTHER_COMMITTEE]) } })

    await tableLoaded()
    const buttons = within(table()).getAllByRole('button', { name: 'Deactivate' })

    // The first row is the signed-in account.
    expect(buttons[0]).toBeDisabled()
    expect(buttons[1]).toBeEnabled()
  })

  it('will not let you deactivate the last committee account', async () => {
    open({ 'GET /users': { status: 200, body: pageOf([TEACHER_ACCOUNT, OTHER_COMMITTEE]) } })

    await tableLoaded()
    const buttons = within(table()).getAllByRole('button', { name: 'Deactivate' })

    // Neither row is the signed-in account, but the committee one is the last
    // active committee account, so switching it off would lock everyone out.
    expect(buttons[1]).toBeDisabled()
  })

  it('asks before resetting a password and then shows the new one', async () => {
    open({
      'POST /users/3/reset-password': {
        status: 200,
        body: { temporary_password: 'Quiet-River-9930' },
      },
    })

    await tableLoaded()
    await userEvent.click(
      within(table()).getAllByRole('button', { name: 'Reset password' })[1],
    )

    const question = within(dialog())
    expect(question.getByText('Reset the password of Ajwad Abrar?')).toBeInTheDocument()
    expect(
      question.getByText('Their current password will stop working.'),
    ).toBeInTheDocument()

    await userEvent.click(question.getByRole('button', { name: 'Reset password' }))

    expect(await screen.findByText('Quiet-River-9930')).toBeInTheDocument()
  })

  it('lists what the bulk flow created and what it skipped', async () => {
    open({
      'POST /users/bulk-teachers': {
        status: 200,
        body: {
          created: [
            {
              email: 'bb@example.test',
              full_name: 'Bushra Bashir',
              temporary_password: 'Amber-Stone-1177',
            },
          ],
          skipped: [{ teacher: 'CC — Chowdhury Chy', reason: 'no email address' }],
        },
      },
    })

    // The button stays dead until the teacher list has arrived, because
    // until then nobody knows whether anyone qualifies. It is looked up again
    // each time, because losing its tooltip replaces the element.
    const bulkButton = () =>
      screen.getByRole('button', { name: 'Create accounts for all teachers' })
    await waitFor(() => expect(bulkButton()).toBeEnabled())
    await userEvent.click(bulkButton())

    // Only BB has an email address and no account.
    expect(dialog()).toHaveTextContent(
      'Create accounts for 1 teachers who have an email address and no account?',
    )

    await userEvent.click(screen.getByRole('button', { name: 'Create accounts' }))

    expect(await screen.findByText('Amber-Stone-1177')).toBeInTheDocument()
    expect(screen.getByText('Skipped: 1 teachers without an email address.')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Download as CSV' })).toBeEnabled()
  })

  it('cannot start the bulk flow when no teacher qualifies', async () => {
    open({ 'GET /teachers': { status: 200, body: pageOf([NO_EMAIL]) } })

    await tableLoaded()

    expect(
      screen.getByRole('button', { name: 'Create accounts for all teachers' }),
    ).toBeDisabled()
  })

  it('opens the form with the teacher already chosen when it is sent one', async () => {
    open({}, '/app/users?teacher=8')

    expect(await screen.findByRole('heading', { name: 'Add user' })).toBeInTheDocument()
    const form = within(dialog())
    expect(form.getByLabelText(/Role/)).toHaveValue('teacher')
    expect(await form.findByLabelText(/Teacher/)).toHaveValue('8')
  })

  it('says so when the list cannot be loaded', async () => {
    open({ 'GET /users': { status: 500, body: null } })

    expect(await screen.findByText('Could not load users.')).toBeInTheDocument()
  })
})
