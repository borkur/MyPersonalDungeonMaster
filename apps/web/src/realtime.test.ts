// @vitest-environment node
// Live delivery under row-level security (INV-5, E02-REQ-10/11). Runs against local Supabase;
// skipped unless SUPABASE_URL, SUPABASE_ANON_KEY and SUPABASE_SERVICE_ROLE_KEY are set.
import { createClient, type SupabaseClient } from '@supabase/supabase-js'
import { describe, expect, it } from 'vitest'

const env = (globalThis as unknown as { process: { env: Record<string, string | undefined> } }).process.env
const URL = env.SUPABASE_URL
const ANON = env.SUPABASE_ANON_KEY
const SERVICE = env.SUPABASE_SERVICE_ROLE_KEY
const configured = Boolean(URL && ANON && SERVICE)

const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms))

async function waitFor(cond: () => boolean, ms = 10000) {
  const end = Date.now() + ms
  while (!cond() && Date.now() < end) await sleep(100)
}

/** A confirmed password user from the admin API, signed in (anonymous sign-in is off). */
async function makeUser(service: SupabaseClient<any, any, any>) {
  const email = `rt-${crypto.randomUUID()}@example.test`
  const password = crypto.randomUUID()
  const made = await service.auth.admin.createUser({ email, password, email_confirm: true })
  if (made.error || !made.data.user) throw new Error('user creation failed')
  const c = createClient(URL!, ANON!, { auth: { persistSession: false, autoRefreshToken: false } })
  const { error } = await c.auth.signInWithPassword({ email, password })
  if (error) throw new Error('sign-in failed')
  return { c, id: made.data.user.id }
}

describe.skipIf(!configured)('Realtime under row-level security', () => {
  it('delivers table messages and turn changes to members, whispers to recipients only', async () => {
    const service = createClient(URL!, SERVICE!, { auth: { persistSession: false, autoRefreshToken: false } })
    const make = async () => {
      return makeUser(service)
    }
    const [a, b, c, outsider] = [await make(), await make(), await make(), await make()]

    const created = await service.rpc('create_game_table', { p_name: 'Realtime', p_user_id: a.id })
    expect(created.error).toBeNull()
    const row = (created.data as { game_table_id: string; member_id: string }[])[0]
    const tableId = row.game_table_id
    const added = await service
      .from('member')
      .insert([
        { game_table_id: tableId, user_id: b.id, display_name: 'B' },
        { game_table_id: tableId, user_id: c.id, display_name: 'C' },
      ])
      .select('id, user_id')
    expect(added.error).toBeNull()
    const bMember = added.data!.find((m) => m.user_id === b.id)!.id as string

    const seen = new Map<string, string[]>()
    const subscribe = (name: string, client: SupabaseClient<any, any, any>) =>
      new Promise<void>((resolve, reject) => {
        const events: string[] = []
        seen.set(name, events)
        const timer = setTimeout(() => reject(new Error(`${name} did not subscribe`)), 10000)
        client
          .channel(`rt-${name}-${tableId}`)
          .on(
            'postgres_changes',
            { event: 'INSERT', schema: 'public', table: 'message', filter: `game_table_id=eq.${tableId}` },
            (p) => events.push(`message:${(p.new as { body: string }).body}`),
          )
          .on(
            'postgres_changes',
            { event: 'UPDATE', schema: 'public', table: 'game_table', filter: `id=eq.${tableId}` },
            () => events.push('turn'),
          )
          .subscribe((status) => {
            if (status === 'SUBSCRIBED') {
              clearTimeout(timer)
              resolve()
            }
          })
      })
    await Promise.all([
      subscribe('a', a.c),
      subscribe('b', b.c),
      subscribe('c', c.c),
      subscribe('outsider', outsider.c),
    ])
    await sleep(500)

    // Right after `supabase db reset`, Realtime needs a while before it delivers anything.
    // Send probe messages until members a, b and c have each seen one, then forget what every client saw.
    const warmEnd = Date.now() + 40000
    const warm = (n: string) => seen.get(n)!.some((e) => e.startsWith('message:warmup'))
    while (!(warm('a') && warm('b') && warm('c')) && Date.now() < warmEnd) {
      await service
        .from('message')
        .insert({ game_table_id: tableId, member_id: row.member_id, scope: 'table', body: 'warmup' })
      await sleep(1000)
    }
    await sleep(2000) // let the probes reach every client
    for (const events of seen.values()) events.length = 0

    const shared = await service
      .from('message')
      .insert({ game_table_id: tableId, member_id: row.member_id, scope: 'table', body: 'shared' })
    expect(shared.error).toBeNull()
    const w = await service.rpc('whisper', {
      p_table_id: tableId,
      p_user_id: a.id,
      p_body: 'to-b',
      p_recipient_ids: [bMember],
    })
    expect(w.error).toBeNull()
    const dm = await service.rpc('whisper', {
      p_table_id: tableId,
      p_user_id: a.id,
      p_body: 'to-dm',
      p_recipient_ids: [],
    })
    expect(dm.error).toBeNull()
    const turn = await service.from('game_table').update({ dm_turn_started: true }).eq('id', tableId)
    expect(turn.error).toBeNull()

    await waitFor(() => (seen.get('a')?.length ?? 0) >= 4 && (seen.get('b')?.length ?? 0) >= 3 && (seen.get('c')?.length ?? 0) >= 2)
    await sleep(1500) // time for any event that should not arrive

    const sorted = (n: string) => [...(seen.get(n) ?? [])].sort()
    expect(sorted('a')).toEqual(['message:shared', 'message:to-b', 'message:to-dm', 'turn'])
    expect(sorted('b')).toEqual(['message:shared', 'message:to-b', 'turn'])
    expect(sorted('c')).toEqual(['message:shared', 'turn'])
    expect(sorted('outsider')).toEqual([])
  }, 90000)

  it('delivers side-chat questions and answers to every member, not to outsiders', async () => {
    const opts = { auth: { persistSession: false, autoRefreshToken: false } }
    const service = createClient(URL!, SERVICE!, opts)
    const make = async () => {
      return makeUser(service)
    }
    const [a, b, outsider] = [await make(), await make(), await make()]
    const created = await service.rpc('create_game_table', { p_name: 'Side chat', p_user_id: a.id })
    expect(created.error).toBeNull()
    const row = (created.data as { game_table_id: string; member_id: string }[])[0]
    const tableId = row.game_table_id
    const added = await service
      .from('member')
      .insert({ game_table_id: tableId, user_id: b.id, display_name: 'B' })
    expect(added.error).toBeNull()

    const seen = new Map<string, string[]>()
    const subscribe = (name: string, client: SupabaseClient<any, any, any>) =>
      new Promise<void>((resolve, reject) => {
        const events: string[] = []
        seen.set(name, events)
        const timer = setTimeout(() => reject(new Error(`${name} did not subscribe`)), 10000)
        client
          .channel(`sc-${name}-${tableId}`)
          .on(
            'postgres_changes',
            { event: '*', schema: 'public', table: 'side_chat_question', filter: `game_table_id=eq.${tableId}` },
            (p) =>
              events.push(
                `${p.eventType}:${(p.new as { answer: boolean | null }).answer === null ? 'open' : 'answered'}`,
              ),
          )
          .subscribe((status) => {
            if (status === 'SUBSCRIBED') {
              clearTimeout(timer)
              resolve()
            }
          })
      })
    await Promise.all([subscribe('a', a.c), subscribe('b', b.c), subscribe('outsider', outsider.c)])
    await sleep(3000)

    const msg = await service
      .from('message')
      .insert({ game_table_id: tableId, member_id: row.member_id, scope: 'table', body: 'maybe', relevance: 'pending' })
      .select('id')
      .single()
    expect(msg.error).toBeNull()
    const q = await service.rpc('post_side_chat_question', { p_message_id: msg.data!.id, p_body: 'A said: "maybe"' })
    expect(q.error).toBeNull()
    await waitFor(() => (seen.get('a')?.length ?? 0) >= 1 && (seen.get('b')?.length ?? 0) >= 1)
    const answered = await service.rpc('answer_side_chat_question', {
      p_table_id: tableId,
      p_question_id: q.data,
      p_user_id: a.id,
      p_relevant: true,
    })
    expect(answered.error).toBeNull()
    await waitFor(() => (seen.get('a')?.length ?? 0) >= 2 && (seen.get('b')?.length ?? 0) >= 2)
    await sleep(1500)

    expect(seen.get('a')).toEqual(['INSERT:open', 'UPDATE:answered'])
    expect(seen.get('b')).toEqual(['INSERT:open', 'UPDATE:answered'])
    expect(seen.get('outsider')).toEqual([])
  }, 60000)

  it('signals members, not outsiders, when the judge marks a message dropped, and members can read the marker', async () => {
    const service = createClient(URL!, SERVICE!, { auth: { persistSession: false, autoRefreshToken: false } })
    const make = async () => {
      return makeUser(service)
    }
    const [a, b, outsider] = [await make(), await make(), await make()]
    const created = await service.rpc('create_game_table', { p_name: 'Marker', p_user_id: a.id })
    expect(created.error).toBeNull()
    const row = (created.data as { game_table_id: string; member_id: string }[])[0]
    const tableId = row.game_table_id
    const added = await service.from('member').insert({ game_table_id: tableId, user_id: b.id, display_name: 'B' })
    expect(added.error).toBeNull()

    const seen = new Map<string, string[]>()
    const subscribe = (name: string, client: SupabaseClient<any, any, any>) =>
      new Promise<void>((resolve, reject) => {
        const events: string[] = []
        seen.set(name, events)
        const timer = setTimeout(() => reject(new Error(`${name} did not subscribe`)), 10000)
        client
          .channel(`rt-marker-${name}-${tableId}`)
          .on(
            'postgres_changes',
            { event: 'UPDATE', schema: 'public', table: 'message', filter: `game_table_id=eq.${tableId}` },
            (p) => events.push(`UPDATE:${(p.new as { relevance: string }).relevance}`),
          )
          .subscribe((status) => {
            if (status === 'SUBSCRIBED') {
              clearTimeout(timer)
              resolve()
            }
          })
      })
    await Promise.all([subscribe('a', a.c), subscribe('b', b.c), subscribe('outsider', outsider.c)])
    await sleep(3000)

    const msg = await service
      .from('message')
      .insert({ game_table_id: tableId, member_id: row.member_id, scope: 'table', body: 'pizza?', relevance: 'pending' })
      .select('id')
      .single()
    expect(msg.error).toBeNull()
    const set = await service.rpc('set_message_relevance', { p_message_id: msg.data!.id, p_relevance: 'dropped' })
    expect(set.error).toBeNull()
    await waitFor(() => (seen.get('a')?.length ?? 0) >= 1 && (seen.get('b')?.length ?? 0) >= 1)
    await sleep(1500)

    expect(seen.get('a')).toEqual(['UPDATE:dropped'])
    expect(seen.get('b')).toEqual(['UPDATE:dropped'])
    expect(seen.get('outsider')).toEqual([])
    const read = await b.c.from('message').select('relevance').eq('id', msg.data!.id).single()
    expect(read.data).toEqual({ relevance: 'dropped' })
    const hidden = await outsider.c.from('message').select('relevance').eq('id', msg.data!.id)
    expect(hidden.data).toEqual([])
  }, 60000)
  it('delivers a committed scene (author-less DM messages) to members, not to outsiders', async () => {
    const opts = { auth: { persistSession: false, autoRefreshToken: false } }
    const service = createClient(URL!, SERVICE!, opts)
    const [a, b, outsider] = [await makeUser(service), await makeUser(service), await makeUser(service)]
    const created = await service.rpc('create_game_table', { p_name: 'Scene', p_user_id: a.id })
    expect(created.error).toBeNull()
    const row = (created.data as { game_table_id: string; member_id: string }[])[0]
    const tableId = row.game_table_id
    expect((await service.from('member').insert({ game_table_id: tableId, user_id: b.id, display_name: 'B' })).error).toBeNull()
    expect((await service.rpc('set_character', { p_table_id: tableId, p_user_id: a.id, p_name: 'Thorin', p_line: 'A dwarf' })).error).toBeNull()
    const opened = await service.rpc('open_session', { p_table_id: tableId, p_user_id: a.id })
    expect(opened.error).toBeNull()
    const sessionId = (opened.data as { session_id: string }[])[0].session_id

    const seen = new Map<string, string[]>()
    const subscribe = (name: string, client: SupabaseClient<any, any, any>) =>
      new Promise<void>((resolve, reject) => {
        const events: string[] = []
        seen.set(name, events)
        const timer = setTimeout(() => reject(new Error(`${name} did not subscribe`)), 10000)
        client
          .channel(`scene-${name}-${tableId}`)
          .on(
            'postgres_changes',
            { event: 'INSERT', schema: 'public', table: 'message', filter: `game_table_id=eq.${tableId}` },
            (p) => events.push(`${(p.new as { npc_name: string | null }).npc_name ?? 'dm'}`),
          )
          .subscribe((status) => {
            if (status === 'SUBSCRIBED') {
              clearTimeout(timer)
              resolve()
            }
          })
      })
    await Promise.all([subscribe('a', a.c), subscribe('b', b.c), subscribe('outsider', outsider.c)])
    await sleep(3000)

    const done = await service.rpc('commit_scene', {
      p_session_id: sessionId,
      p_npcs: [{ name: 'Mara', voice: 'gravelly' }],
      p_messages: [
        { npc_name: null, body: 'Rain falls.' },
        { npc_name: 'Mara', body: 'Sit down.' },
      ],
    })
    expect(done.error).toBeNull()
    await waitFor(() => (seen.get('a')?.length ?? 0) >= 2 && (seen.get('b')?.length ?? 0) >= 2)
    await sleep(1500)
    expect(seen.get('a')).toEqual(['dm', 'Mara'])
    expect(seen.get('b')).toEqual(['dm', 'Mara'])
    expect(seen.get('outsider')).toEqual([])
  }, 60000)
})
