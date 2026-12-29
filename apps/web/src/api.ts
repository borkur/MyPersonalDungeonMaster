export class ApiError extends Error {
  constructor(
    public status: number,
    public code: string,
    message: string,
  ) {
    super(message)
  }
}

export class NetworkError extends Error {
  constructor() {
    super('Could not reach the service. Try again.')
  }
}

export interface CreatedTable {
  table_id: string
  name: string
  join_link: string
}

const baseUrl = () => (import.meta.env.VITE_DM_URL as string).replace(/\/$/, '')

async function request<T>(path: string, token: string, body?: unknown, method = 'POST'): Promise<T> {
  let res: Response
  try {
    res = await fetch(`${baseUrl()}${path}`, {
      method,
      headers:
        method === 'GET'
          ? { Authorization: `Bearer ${token}` }
          : { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' },
      ...(method === 'GET' ? {} : { body: JSON.stringify(body) }),
    })
  } catch {
    throw new NetworkError()
  }
  let data: any = null
  try {
    data = await res.json()
  } catch {
    // non-JSON body; handled below
  }
  if (!res.ok) {
    const err = data?.error
    throw new ApiError(res.status, err?.code ?? 'http_error', err?.message ?? 'The request failed.')
  }
  return data as T
}

export function createTable(name: string, token: string): Promise<CreatedTable> {
  return request<CreatedTable>('/tables', token, { name })
}

export interface JoinedMember {
  table_id: string
}

export function joinTable(linkToken: string, displayName: string, token: string): Promise<JoinedMember> {
  return request<JoinedMember>(`/join/${encodeURIComponent(linkToken)}`, token, {
    display_name: displayName,
  })
}

export function getJoinTarget(linkToken: string, token: string): Promise<{ name: string }> {
  return request<{ name: string }>(`/join/${encodeURIComponent(linkToken)}`, token, undefined, 'GET')
}

export interface JoinLinkInfo {
  join_link: string
  closed: boolean
}

export function getJoinLink(tableId: string, token: string): Promise<JoinLinkInfo> {
  return request<JoinLinkInfo>(`/tables/${encodeURIComponent(tableId)}/join-link`, token, {})
}

export function revokeJoinLink(tableId: string, token: string): Promise<JoinLinkInfo> {
  return request<JoinLinkInfo>(`/tables/${encodeURIComponent(tableId)}/join-link/revoke`, token, {})
}

export function setTableClosed(tableId: string, closed: boolean, token: string): Promise<JoinLinkInfo> {
  return request<JoinLinkInfo>(
    `/tables/${encodeURIComponent(tableId)}/${closed ? 'close' : 'open'}`,
    token,
    {},
  )
}

export interface SentMessage {
  message_id: string
  body: string
}

export function sendMessage(tableId: string, body: string, token: string): Promise<SentMessage> {
  return request<SentMessage>(`/tables/${encodeURIComponent(tableId)}/messages`, token, { body })
}

export function startDmTurn(tableId: string, token: string): Promise<void> {
  return request<void>(`/tables/${encodeURIComponent(tableId)}/dm-turn`, token, {})
}

export function sendWhisper(
  tableId: string,
  body: string,
  recipientIds: string[],
  token: string,
): Promise<SentMessage> {
  return request<SentMessage>(`/tables/${encodeURIComponent(tableId)}/whispers`, token, {
    body,
    recipient_ids: recipientIds,
  })
}

export function answerSideChat(
  tableId: string,
  questionId: string,
  relevant: boolean,
  token: string,
): Promise<void> {
  return request<void>(
    `/tables/${encodeURIComponent(tableId)}/side-chat/${encodeURIComponent(questionId)}/answer`,
    token,
    { relevant },
  )
}

export interface SavedCharacter {
  character_id: string
  name: string
  line: string
}

export function setCharacter(tableId: string, name: string, line: string, token: string): Promise<SavedCharacter> {
  return request<SavedCharacter>(`/tables/${encodeURIComponent(tableId)}/character`, token, { name, line }, 'PUT')
}

export function startSession(tableId: string, token: string): Promise<void> {
  return request<void>(`/tables/${encodeURIComponent(tableId)}/session`, token, {})
}

export function endSession(tableId: string, token: string): Promise<void> {
  return request<void>(`/tables/${encodeURIComponent(tableId)}/session/end`, token, {})
}

export interface AdminTable {
  table_id: string
  name: string
  creator: string | null
  member_count: number
  open_session_id: string | null
}

export interface AdminDecision {
  id: string
  kind: string
  tier: string
  model: string
  input: string | null
  output: string | null
  input_tokens: number
  output_tokens: number
  cost_micros: number
  outcome: string
  error: string | null
  cut: boolean
  created_at: string
}

export interface AdminTableView {
  table_id: string
  name: string
  characters: { member: string; name: string; line: string }[]
  roster: { name: string; voice: string }[]
  talk: { speaker: string; text: string }[]
  session: { open: boolean; spend_micros?: number }
  ceiling_micros: number
  decisions: AdminDecision[]
}

/** Every table, for the site owner. A 403 means the account is not an admin. */
export async function listAdminTables(token: string): Promise<AdminTable[]> {
  return (await request<{ tables: AdminTable[] }>('/admin/tables', token, undefined, 'GET')).tables
}

export function getAdminTable(tableId: string, token: string): Promise<AdminTableView> {
  return request<AdminTableView>(`/admin/tables/${encodeURIComponent(tableId)}`, token, undefined, 'GET')
}
