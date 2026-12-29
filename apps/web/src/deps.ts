import * as api from './api'
import * as session from './session'

export interface Deps {
  /** True when a session is stored. Never signs in. */
  getSession(): Promise<boolean>
  /** Emails a sign-in link that returns to `redirectTo`. */
  requestSignInLink(email: string, redirectTo: string): Promise<void>
  /** Calls back with whether a session exists; returns an unsubscribe. */
  onAuthChange(callback: (signedIn: boolean) => void): () => void
  createTable(name: string): Promise<api.CreatedTable>
  /** Joins by the link's token; resolves to the table id. */
  joinTable(linkToken: string, displayName: string): Promise<string>
  /** The table's name for a join link token. */
  getJoinTarget(linkToken: string): Promise<string>
  getJoinLink(tableId: string): Promise<api.JoinLinkInfo>
  revokeJoinLink(tableId: string): Promise<api.JoinLinkInfo>
  setTableClosed(tableId: string, closed: boolean): Promise<api.JoinLinkInfo>
  getUserId(): Promise<string>
  listMembers(tableId: string): Promise<session.TableMember[]>
  findMyTable(): Promise<session.MyTable | null>
  sendMessage(tableId: string, body: string): Promise<void>
  sendWhisper(tableId: string, body: string, recipientIds: string[]): Promise<void>
  startDmTurn(tableId: string): Promise<void>
  listMessages(tableId: string): Promise<session.TableMessage[]>
  listWhispers(tableId: string): Promise<session.Whisper[]>
  listSideChat(tableId: string): Promise<session.SideChatQuestion[]>
  answerSideChat(tableId: string, questionId: string, relevant: boolean): Promise<void>
  listCharacters(tableId: string): Promise<session.Character[]>
  hasOpenSession(tableId: string): Promise<boolean>
  setCharacter(tableId: string, name: string, line: string): Promise<void>
  startSession(tableId: string): Promise<void>
  endSession(tableId: string): Promise<void>
  getTable(tableId: string): Promise<session.TableInfo>
  subscribeTable(tableId: string, onChange: () => void): () => void
  /** Every table, read only; rejects with a 403 ApiError unless the account is an admin. */
  listAdminTables(): Promise<api.AdminTable[]>
  getAdminTable(tableId: string): Promise<api.AdminTableView>
}

export const liveDeps: Deps = {
  getSession: session.getSession,
  requestSignInLink: session.requestSignInLink,
  onAuthChange: session.onAuthChange,
  createTable: async (name) => api.createTable(name, await session.getAccessToken()),
  joinTable: async (linkToken, name) =>
    (await api.joinTable(linkToken, name, await session.getAccessToken())).table_id,
  getJoinTarget: async (linkToken) => (await api.getJoinTarget(linkToken, await session.getAccessToken())).name,
  getJoinLink: async (id) => api.getJoinLink(id, await session.getAccessToken()),
  revokeJoinLink: async (id) => api.revokeJoinLink(id, await session.getAccessToken()),
  setTableClosed: async (id, closed) => api.setTableClosed(id, closed, await session.getAccessToken()),
  getUserId: session.getUserId,
  listMembers: session.listMembers,
  findMyTable: session.findMyTable,
  sendMessage: async (id, body) => {
    await api.sendMessage(id, body, await session.getAccessToken())
  },
  sendWhisper: async (id, body, recipientIds) => {
    await api.sendWhisper(id, body, recipientIds, await session.getAccessToken())
  },
  startDmTurn: async (id) => api.startDmTurn(id, await session.getAccessToken()),
  listMessages: session.listMessages,
  listWhispers: session.listWhispers,
  listSideChat: session.listSideChat,
  answerSideChat: async (id, questionId, relevant) => {
    await api.answerSideChat(id, questionId, relevant, await session.getAccessToken())
  },
  listCharacters: session.listCharacters,
  hasOpenSession: session.hasOpenSession,
  setCharacter: async (id, name, line) => {
    await api.setCharacter(id, name, line, await session.getAccessToken())
  },
  startSession: async (id) => api.startSession(id, await session.getAccessToken()),
  endSession: async (id) => api.endSession(id, await session.getAccessToken()),
  getTable: session.getTable,
  subscribeTable: session.subscribeTable,
  listAdminTables: async () => api.listAdminTables(await session.getAccessToken()),
  getAdminTable: async (id) => api.getAdminTable(id, await session.getAccessToken()),
}
