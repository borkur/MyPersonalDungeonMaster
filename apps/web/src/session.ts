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
