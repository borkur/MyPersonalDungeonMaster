import { createClient } from '@supabase/supabase-js'

let client: ReturnType<typeof createClient> | null = null

function supabase() {
  client ??= createClient(
    import.meta.env.VITE_SUPABASE_URL as string,
    import.meta.env.VITE_SUPABASE_ANON_KEY as string,
  )
  return client
}

/** The stored session's access token. Never signs in: no session throws. */
export async function getAccessToken(): Promise<string> {
  const { data, error } = await supabase().auth.getSession()
  if (error) throw new Error('Could not read the session. Try again.')
  if (!data.session) throw new Error('Sign in to continue.')
  return data.session.access_token
}

/** True when a non-anonymous session is stored (or arrived in the URL from an email link). A leftover anonymous session counts as signed out. Never signs in. */
export async function getSession(): Promise<boolean> {
  const { data, error } = await supabase().auth.getSession()
  if (error) throw new Error('Could not read the session. Try again.')
  return data.session !== null && !data.session.user?.is_anonymous
}

/** Asks Supabase Auth to email a sign-in link that returns to `redirectTo`. */
export async function requestSignInLink(email: string, redirectTo: string): Promise<void> {
  const { error } = await supabase().auth.signInWithOtp({ email, options: { emailRedirectTo: redirectTo } })
  if (error) throw new Error('Could not send the sign-in link. Try again.')
}

/** Calls back with whether a session exists, on every sign-in and sign-out. Returns an unsubscribe. */
export function onAuthChange(callback: (signedIn: boolean) => void): () => void {
  const { data } = supabase().auth.onAuthStateChange((_event, sess) => callback(sess !== null))
  return () => data.subscription.unsubscribe()
}

/** The signed-in user's id, from the session. */
export async function getUserId(): Promise<string> {
  const { data, error } = await supabase().auth.getSession()
  if (error || !data.session) throw new Error('Could not read the session. Try again.')
  return data.session.user.id
}

export interface TableMember {
  id: string
  name: string
  userId: string
}

/** Read-only; row-level security limits this to tables the user belongs to. */
export async function listMembers(tableId: string): Promise<TableMember[]> {
  const { data, error } = await supabase()
    .from('member')
    .select('id, display_name, user_id')
    .eq('game_table_id', tableId)
  if (error) throw new Error('Could not load the members list.')
  return ((data ?? []) as { id: string; display_name: string; user_id: string }[]).map((r) => ({
    id: r.id,
    name: r.display_name,
    userId: r.user_id,
  }))
}

export interface MyTable {
  id: string
  name: string
}

/** Read-only. Uses the stored session only: never signs in. No session means no table. */
export async function findMyTable(): Promise<MyTable | null> {
  const sb = supabase()
  const { data: sess, error: sessError } = await sb.auth.getSession()
  if (sessError) throw new Error('Could not read the session. Try again.')
  if (!sess.session) return null
  const { data, error } = await sb
    .from('member')
    .select('game_table_id, game_table(id, name)')
    .eq('user_id', sess.session.user.id)
    .order('created_at', { ascending: true }) // v1: one table per member; if more, the oldest is stable
  if (error) throw new Error('Could not load your table.')
  const row = ((data ?? []) as unknown as { game_table: { id: string; name: string } | null }[])[0]
  return row?.game_table ? { id: row.game_table.id, name: row.game_table.name } : null
}

export interface TableMessage {
  id: string
  body: string
  created_at: string
  sender: string
  /** The NPC speaking, or null for a member or the DM's narration (a message with no author and no NPC). */
  npcName: string | null
  /** True for a DM or NPC message: it has no member author. */
  fromDm: boolean
  /** True when the DM judged the message off-topic (marker `dropped`). Null or other markers: false. */
  dropped: boolean
}

export const MESSAGE_LIMIT = 1000 // the service's PostgREST max_rows; the newest are kept past it

/** Read-only; oldest first, the newest MESSAGE_LIMIT. The sender name comes from the member join. */
export async function listMessages(tableId: string): Promise<TableMessage[]> {
  const { data, error } = await supabase()
    .from('message')
    .select('id, body, created_at, relevance, npc_name, member:member!member_id(display_name)')
    .eq('game_table_id', tableId)
    .eq('scope', 'table') // the policy also returns the caller's whispers; the shared area shows table messages only
    .order('created_at', { ascending: false })
    .limit(MESSAGE_LIMIT)
  if (error) throw new Error('Could not load the messages.')
  type Row = {
    id: string
    body: string
    created_at: string
    relevance: string | null
    npc_name?: string | null
    member: { display_name: string } | null
  }
  return ((data ?? []) as unknown as Row[]).reverse().map((r) => ({
    id: r.id,
    body: r.body,
    created_at: r.created_at,
    sender: r.member?.display_name ?? '',
    npcName: r.npc_name ?? null,
    fromDm: r.member === null,
    dropped: r.relevance === 'dropped',
  }))
}

export interface Whisper {
  id: string
  body: string
  created_at: string
  sender: string
  /** Recipient names; empty for a whisper to the DM alone. */
  recipients: string[]
}

/** Read-only; whispers the caller may read (row-level security), oldest first, the newest MESSAGE_LIMIT. */
export async function listWhispers(tableId: string): Promise<Whisper[]> {
  const { data, error } = await supabase()
    .from('message')
    .select(
      'id, body, created_at, member:member!member_id(display_name), message_recipient(member(display_name))',
    )
    .eq('game_table_id', tableId)
    .in('scope', ['members', 'dm_only'])
    .order('created_at', { ascending: false })
    .limit(MESSAGE_LIMIT)
  if (error) throw new Error('Could not load the whispers.')
  type Row = {
    id: string
    body: string
    created_at: string
    member: { display_name: string } | null
    message_recipient: { member: { display_name: string } | null }[] | null
  }
  return ((data ?? []) as unknown as Row[]).reverse().map((r) => ({
    id: r.id,
    body: r.body,
    created_at: r.created_at,
    sender: r.member?.display_name ?? '',
    recipients: (r.message_recipient ?? []).map((x) => x.member?.display_name ?? ''),
  }))
}

export interface SideChatQuestion {
  id: string
  body: string
  created_at: string
  /** The speaker's user id: only that member gets the yes and no controls. */
  speakerUserId: string
  /** null while open, else the speaker's answer (true: about the game). */
  answer: boolean | null
}

/** Read-only; every member of the table may read its side chat (row-level security). Oldest first. */
export async function listSideChat(tableId: string): Promise<SideChatQuestion[]> {
  const { data, error } = await supabase()
    .from('side_chat_question')
    .select('id, body, created_at, answer, speaker:member!speaker_member_id(user_id)')
    .eq('game_table_id', tableId)
    .order('created_at', { ascending: false })
    .limit(MESSAGE_LIMIT)
  if (error) throw new Error('Could not load the side chat.')
  type Row = {
    id: string
    body: string
    created_at: string
    answer: boolean | null
    speaker: { user_id: string } | null
  }
  return ((data ?? []) as unknown as Row[]).reverse().map((r) => ({
    id: r.id,
    body: r.body,
    created_at: r.created_at,
    speakerUserId: r.speaker?.user_id ?? '',
    answer: r.answer,
  }))
}

export interface Character {
  id: string
  memberId: string
  name: string
  line: string
}

/** Read-only; every member may read the table's characters (row-level security). */
export async function listCharacters(tableId: string): Promise<Character[]> {
  const { data, error } = await supabase()
    .from('character')
    .select('id, member_id, name, line')
    .eq('game_table_id', tableId)
    .order('updated_at', { ascending: true })
  if (error) throw new Error('Could not load the characters.')
  return ((data ?? []) as { id: string; member_id: string; name: string; line: string }[]).map((r) => ({
    id: r.id,
    memberId: r.member_id,
    name: r.name,
    line: r.line,
  }))
}

/** Read-only. True when the table has a session that has not ended. */
export async function hasOpenSession(tableId: string): Promise<boolean> {
  const { data, error } = await supabase()
    .from('game_session')
    .select('id')
    .eq('game_table_id', tableId)
    .is('ended_at', null)
  if (error) throw new Error('Could not load the session.')
  return (data ?? []).length > 0
}

export interface TableInfo {
  name: string
  dm_turn_started: boolean
  created_by: string
}

/** Read-only. */
export async function getTable(tableId: string): Promise<TableInfo> {
  const { data, error } = await supabase()
    .from('game_table')
    .select('name, dm_turn_started, created_by')
    .eq('id', tableId)
    .single()
  if (error || !data) throw new Error('Could not load the table.')
  const row = data as unknown as TableInfo
  return { name: row.name, dm_turn_started: row.dm_turn_started, created_by: row.created_by }
}

/** Live signal: calls onChange on a new or re-marked message, a new or answered side-chat question, or a change to the table, and each time the
 * channel (re)connects, so anything missed while it was down is re-read. Returns an unsubscribe. */
export function subscribeTable(tableId: string, onChange: () => void): () => void {
  const sb = supabase()
  const channel = sb
    .channel(`table-${tableId}`)
    .on(
      'postgres_changes',
      { event: 'INSERT', schema: 'public', table: 'message', filter: `game_table_id=eq.${tableId}` },
      () => onChange(),
    )
    .on(
      'postgres_changes',
      // the judge sets a message's marker after it is stored
      { event: 'UPDATE', schema: 'public', table: 'message', filter: `game_table_id=eq.${tableId}` },
      () => onChange(),
    )
    .on(
      'postgres_changes',
      { event: '*', schema: 'public', table: 'side_chat_question', filter: `game_table_id=eq.${tableId}` },
      () => onChange(),
    )
    .on(
      'postgres_changes',
      { event: '*', schema: 'public', table: 'character', filter: `game_table_id=eq.${tableId}` },
      () => onChange(),
    )
    .on(
      'postgres_changes',
      { event: '*', schema: 'public', table: 'game_session', filter: `game_table_id=eq.${tableId}` },
      () => onChange(),
    )
    .on(
      'postgres_changes',
      { event: 'UPDATE', schema: 'public', table: 'game_table', filter: `id=eq.${tableId}` },
      () => onChange(),
    )
    .subscribe((status) => {
      if (status === 'SUBSCRIBED') onChange()
    })
  return () => {
    void sb.removeChannel(channel)
  }
}
