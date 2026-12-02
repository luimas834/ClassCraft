// Asks the backend whether it and the database are healthy.
// Components never call the server by themselves; they use this file, which
// goes through the one client in client.js.

import { api } from './client.js'

export function getHealth() {
  return api.get('/health')
}
