import * as api from './api'
import * as session from './session'

export interface Deps {
  ensureSession(): Promise<void>
  createTable(name: string): Promise<api.CreatedTable>
  joinTable(tableId: string, displayName: string): Promise<void>
  listMembers(tableId: string): Promise<string[]>
  findMyTable(): Promise<session.MyTable | null>
}

export const liveDeps: Deps = {
  ensureSession: async () => {
    await session.getAccessToken()
  },
  createTable: async (name) => api.createTable(name, await session.getAccessToken()),
  joinTable: async (id, name) => api.joinTable(id, name, await session.getAccessToken()),
  listMembers: session.listMembers,
  findMyTable: session.findMyTable,
}
