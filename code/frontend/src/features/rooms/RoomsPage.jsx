// SCR-12 Rooms.
//
// Two things on one screen: the card of room groups on the left, and the table
// of rooms on the right. A room that belongs to no group is a fixed room, and
// the table says so in words.

import { useState } from 'react'
import { DoorOpen, Pencil, Plus, Trash2 } from 'lucide-react'
import { Link, useNavigate } from 'react-router-dom'

import RoomForm from './RoomForm.jsx'
import RoomGroupForm from './RoomGroupForm.jsx'
import {
  useCreateRoom,
  useCreateRoomGroup,
  useDeleteRoom,
  useDeleteRoomGroup,
  useRoomGroups,
  useRooms,
  useUpdateRoom,
  useUpdateRoomGroup,
} from '../../api/rooms.js'
import Button from '../../components/ui/Button.jsx'
import ConfirmDialog from '../../components/ui/ConfirmDialog.jsx'
import EmptyState from '../../components/ui/EmptyState.jsx'
import FilterSelect from '../../components/ui/FilterSelect.jsx'
import IconButton from '../../components/ui/IconButton.jsx'
import ListPage from '../../components/ui/ListPage.jsx'
import Table from '../../components/ui/Table.jsx'
import { notify } from '../../components/ui/Toaster.jsx'
import { ROOM_KINDS, kindLabel } from '../../lib/kinds.js'
import { useListQuery } from '../../lib/useListQuery.js'

const FILTERS = ['kind', 'room_group_id']

// The card on the left: the groups, with how many rooms each holds.
function RoomGroupsCard({ groups, onAdd, onEdit }) {
  return (
    <aside className="w-full shrink-0 rounded-control border border-border bg-surface p-3 lg:w-72">
      <h2 className="mb-1 text-section font-semibold text-text">Room groups</h2>
      <p className="mb-3 text-detail text-muted">
        Rooms in one group are interchangeable: a lesson may be put in any of them.
      </p>

      <ul className="mb-3 flex flex-col gap-1">
        {groups.map((group) => (
          <li
            key={group.id}
            className="flex items-center justify-between gap-2 rounded-control px-2 py-1 hover:bg-page"
          >
            <span className="text-body text-text">
              {group.name} · <span className="tabular text-muted">{group.room_count} rooms</span>
            </span>
            <IconButton icon={Pencil} label={`Edit ${group.name}`} onClick={() => onEdit(group)} />
          </li>
        ))}
        {groups.length === 0 && <li className="px-2 text-body text-muted">No room groups yet.</li>}
      </ul>

      <Button variant="secondary" icon={Plus} onClick={onAdd} fullWidth>
        Add room group
      </Button>
    </aside>
  )
}

export default function RoomsPage() {
  const list = useListQuery({ filters: FILTERS, defaultSort: 'name' })
  const { data, isPending, isError, refetch } = useRooms(list.query)
  const groupsQuery = useRoomGroups()
  const navigate = useNavigate()

  const createRoom = useCreateRoom()
  const updateRoom = useUpdateRoom()
  const deleteRoom = useDeleteRoom()
  const createGroup = useCreateRoomGroup()
  const updateGroup = useUpdateRoomGroup()
  const deleteGroup = useDeleteRoomGroup()

  const [roomFormFor, setRoomFormFor] = useState(null)
  const [groupFormFor, setGroupFormFor] = useState(null)
  const [deleteRoomFor, setDeleteRoomFor] = useState(null)
  const [deleteGroupFor, setDeleteGroupFor] = useState(null)
  // What the server said when it refused to remove something still in use.
  const [inUse, setInUse] = useState(null)

  const rooms = data ? data.items : []
  const total = data ? data.total : undefined
  const groups = groupsQuery.data ?? []

  function groupName(id) {
    const found = groups.find((group) => group.id === id)
    return found ? found.name : null
  }

  async function saveRoom(values) {
    if (roomFormFor && roomFormFor.id) {
      await updateRoom.mutateAsync({ id: roomFormFor.id, ...values })
    } else {
      await createRoom.mutateAsync(values)
    }
    notify.done('Room saved')
    setRoomFormFor(null)
  }

  async function saveGroup(values) {
    if (groupFormFor && groupFormFor.id) {
      await updateGroup.mutateAsync({ id: groupFormFor.id, ...values })
    } else {
      await createGroup.mutateAsync(values)
    }
    notify.done('Room group saved')
    setGroupFormFor(null)
  }

  // Both deletes do the same two things, so they share one helper.
  async function tryDelete(run, afterwards, said) {
    try {
      await run()
      notify.done(said)
      afterwards()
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
    { key: 'name', title: 'Name', sortable: true, render: (row) => <span className="font-medium">{row.name}</span> },
    { key: 'kind', title: 'Type', sortable: true, render: (row) => kindLabel(ROOM_KINDS, row.kind) },
    {
      key: 'room_group_id',
      title: 'Room group',
      render: (row) => groupName(row.room_group_id) ?? <span className="text-muted">Fixed room</span>,
    },
    {
      key: 'capacity',
      title: 'Seats',
      sortable: true,
      render: (row) => <span className="tabular">{row.capacity ?? '—'}</span>,
    },
    {
      key: 'lessons',
      title: 'Lessons',
      render: (row) => <span className="tabular text-muted">{row.lesson_count}</span>,
    },
    {
      key: 'actions',
      title: 'Actions',
      className: 'w-40',
      render: (row) => (
        <div className="flex items-center gap-1">
          <IconButton icon={Pencil} label="Edit" onClick={() => setRoomFormFor(row)} />
          <Button variant="ghost" onClick={() => navigate(`/app/data/time-off?room=${row.id}`)}>
            Time off
          </Button>
          <IconButton
            icon={Trash2}
            label="Delete"
            onClick={() => {
              setInUse(null)
              setDeleteRoomFor(row)
            }}
          />
        </div>
      ),
    },
  ]

  return (
    <>
      <ListPage
        title="Rooms"
        count={total}
        primaryAction={
          <Button variant="primary" icon={Plus} onClick={() => setRoomFormFor({})}>
            Add room
          </Button>
        }
        searchLabel="Search rooms"
        searchValue={list.typed}
        onSearch={list.setTyped}
        filters={
          <>
            <FilterSelect
              label="Type"
              value={list.filters.kind}
              onChange={(value) => list.setFilter('kind', value)}
              options={ROOM_KINDS}
            />
            <FilterSelect
              label="Room group"
              value={list.filters.room_group_id}
              onChange={(value) => list.setFilter('room_group_id', value)}
              options={groups.map((group) => ({ value: String(group.id), label: group.name }))}
            />
          </>
        }
        isFiltered={list.isFiltered}
        onClearFilters={list.clearFilters}
        isLoading={isPending}
        isError={isError}
        errorMessage="Could not load rooms."
        onRetry={refetch}
        isEmpty={rooms.length === 0}
        columnCount={columns.length}
        emptyState={
          <EmptyState
            icon={DoorOpen}
            title="No rooms yet."
            actions={
              <>
                <Button variant="primary" icon={Plus} onClick={() => setRoomFormFor({})}>
                  Add room
                </Button>
                <Link to="/app/import">
                  <Button variant="secondary">Import data</Button>
                </Link>
              </>
            }
          />
        }
        aside={
          <RoomGroupsCard
            groups={groups}
            onAdd={() => setGroupFormFor({})}
            onEdit={(group) => setGroupFormFor(group)}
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
          caption="Rooms"
          columns={columns}
          rows={rooms}
          sort={list.sort}
          onSort={list.setSort}
        />
      </ListPage>

      <RoomForm
        open={Boolean(roomFormFor)}
        room={roomFormFor && roomFormFor.id ? roomFormFor : null}
        groups={groups}
        onClose={() => setRoomFormFor(null)}
        onSave={saveRoom}
        saving={createRoom.isPending || updateRoom.isPending}
      />

      <RoomGroupForm
        open={Boolean(groupFormFor)}
        group={groupFormFor}
        onClose={() => setGroupFormFor(null)}
        onSave={saveGroup}
        onDelete={() => {
          const group = groupFormFor
          setGroupFormFor(null)
          setInUse(null)
          setDeleteGroupFor(group)
        }}
        saving={createGroup.isPending || updateGroup.isPending}
      />

      {deleteRoomFor && (
        <ConfirmDialog
          open
          onClose={() => {
            setDeleteRoomFor(null)
            setInUse(null)
          }}
          onConfirm={() =>
            tryDelete(
              () => deleteRoom.mutateAsync(deleteRoomFor.id),
              () => setDeleteRoomFor(null),
              'Room deleted',
            )
          }
          confirmLoading={deleteRoom.isPending}
          title={`Delete room ${deleteRoomFor.name}?`}
          body={inUse ?? 'This cannot be undone.'}
          confirmLabel="Delete room"
        />
      )}

      {deleteGroupFor && (
        <ConfirmDialog
          open
          onClose={() => {
            setDeleteGroupFor(null)
            setInUse(null)
          }}
          onConfirm={() =>
            tryDelete(
              () => deleteGroup.mutateAsync(deleteGroupFor.id),
              () => setDeleteGroupFor(null),
              'Room group deleted',
            )
          }
          confirmLoading={deleteGroup.isPending}
          title={`Delete room group ${deleteGroupFor.name}?`}
          body={inUse ?? 'The rooms in it become fixed rooms.'}
          confirmLabel="Delete group"
        />
      )}
    </>
  )
}
