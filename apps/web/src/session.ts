import { createClient } from '@supabase/supabase-js'

let client: ReturnType<typeof createClient> | null = null

function supabase() {
  client ??= createClient(
    import.meta.env.VITE_SUPABASE_URL as string,
    import.meta.env.VITE_SUPABASE_ANON_KEY as string,
  )
  return client
}

/** Reuse an existing session, else sign in anonymously. Returns the access token. */
let pending: Promise<string> | null = null

export function getAccessToken(): Promise<string> {
  pending ??= fetchAccessToken().finally(() => {
    pending = null
  })
  return pending
}

async function fetchAccessToken(): Promise<string> {
  const sb = supabase()
  const { data, error: readError } = await sb.auth.getSession()
  if (readError) throw new Error('Could not read the session. Try again.')
  if (data.session) return data.session.access_token
  const { data: signedIn, error } = await sb.auth.signInAnonymously()
  if (error || !signedIn.session) throw new Error('Could not start a session. Try again.')
  return signedIn.session.access_token
}

/** Read-only; row-level security limits this to tables the user belongs to. */
export async function listMembers(tableId: string): Promise<string[]> {
  const { data, error } = await supabase()
    .from('member')
    .select('display_name')
    .eq('game_table_id', tableId)
  if (error) throw new Error('Could not load the members list.')
  return ((data ?? []) as { display_name: string }[]).map((r) => r.display_name)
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
