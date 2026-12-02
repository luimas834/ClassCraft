// The rooms and the room groups (Part 6.5).
//
// Rooms in one group are interchangeable, so a lesson may be put in any of
// them. A room with no group is a fixed room.

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { api } from './client.js'

const ROOMS = 'rooms'
const GROUPS = 'room-groups'

export function useRooms(query) {
  return useQuery({
    queryKey: [ROOMS, query],
    queryFn: () => api.get('/rooms', { query }),
  })
}

export function useRoomGroups() {
  return useQuery({
    queryKey: [GROUPS],
    queryFn: () => api.get('/room-groups'),
  })
}

// A change to a group changes what the rooms table shows, so both lists go.
function useRoomWrite(write) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: write,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [ROOMS] })
      queryClient.invalidateQueries({ queryKey: [GROUPS] })
    },
  })
}

export function useCreateRoom() {
  return useRoomWrite((body) => api.post('/rooms', body))
}

export function useUpdateRoom() {
  return useRoomWrite(({ id, ...body }) => api.patch(`/rooms/${id}`, body))
}

export function useDeleteRoom() {
  return useRoomWrite((id) => api.delete(`/rooms/${id}`))
}

export function useCreateRoomGroup() {
  return useRoomWrite((body) => api.post('/room-groups', body))
}

export function useUpdateRoomGroup() {
  return useRoomWrite(({ id, ...body }) => api.patch(`/room-groups/${id}`, body))
}

export function useDeleteRoomGroup() {
  return useRoomWrite((id) => api.delete(`/room-groups/${id}`))
}
