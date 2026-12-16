import * as api from './api'
import * as session from './session'

export interface Deps {
  ensureSession(): Promise<void>
  createTable(name: string): Promise<api.CreatedTable>
  joinTable(tableId: string, displayName: string): Promise<void>
  listMembers(tableId: string): Promise<string[]>
  findMyTable(): Promise<session.MyTable | null>
  sendMessage(tableId: string, body: string): Promise<void>
  startDmTurn(tableId: string): Promise<void>
  listMessages(tableId: string): Promise<session.TableMessage[]>
  getTable(tableId: string): Promise<session.TableInfo>
  subscribeTable(tableId: string, onChange: () => void): () => void
}

export const liveDeps: Deps = {
  ensureSession: async () => {
    await session.getAccessToken()
  },
  createTable: async (name) => api.createTable(name, await session.getAccessToken()),
  joinTable: async (id, name) => api.joinTable(id, name, await session.getAccessToken()),
  listMembers: session.listMembers,
  findMyTable: session.findMyTable,
  sendMessage: async (id, body) => {
    await api.sendMessage(id, body, await session.getAccessToken())
  },
  startDmTurn: async (id) => api.startDmTurn(id, await session.getAccessToken()),
  listMessages: session.listMessages,
  getTable: session.getTable,
  subscribeTable: session.subscribeTable,
}
