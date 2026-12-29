import { beforeEach, expect, test, vi } from 'vitest'

const getSession = vi.fn()
const signInAnonymously = vi.fn()
const signInWithOtp = vi.fn()
const onAuthStateChange = vi.fn()
const eq = vi.fn()
const order = vi.fn()
const select = vi.fn(() => ({ eq }))
const from = vi.fn(() => ({ select }))
const on = vi.fn()
const subscribe = vi.fn()
const fakeChannel = { on, subscribe }
const channel = vi.fn(() => fakeChannel)
const removeChannel = vi.fn()

vi.mock('@supabase/supabase-js', () => ({
  createClient: () => ({ auth: { getSession, signInAnonymously, signInWithOtp, onAuthStateChange }, from, channel, removeChannel }),
}))

async function load() {
  vi.resetModules()
  return import('./session')
}

beforeEach(() => {
  vi.clearAllMocks()
})

test('getAccessToken returns the stored session token', async () => {
  getSession.mockResolvedValue({ data: { session: { access_token: 'old' } }, error: null })
  const { getAccessToken } = await load()
  expect(await getAccessToken()).toBe('old')
})

test('E16-REQ-01 with no session getAccessToken throws and never signs in', async () => {
  getSession.mockResolvedValue({ data: { session: null }, error: null })
  const { getAccessToken } = await load()
  await expect(getAccessToken()).rejects.toThrow('Sign in to continue')
  expect(signInWithOtp).not.toHaveBeenCalled()
  expect(signInAnonymously).not.toHaveBeenCalled()
})

test('a session read error rejects', async () => {
  getSession.mockResolvedValue({ data: { session: null }, error: new Error('storage') })
  const { getAccessToken, getSession: has } = await load()
  await expect(getAccessToken()).rejects.toThrow('Could not read the session')
  await expect(has()).rejects.toThrow('Could not read the session')
})

test('getSession treats a leftover anonymous session as signed out', async () => {
  const { getSession: has } = await load()
  getSession.mockResolvedValue({ data: { session: { access_token: 'x', user: { is_anonymous: true } } }, error: null })
  expect(await has()).toBe(false)
  getSession.mockResolvedValue({ data: { session: { access_token: 'x', user: { is_anonymous: false } } }, error: null })
  expect(await has()).toBe(true)
})

test('getSession says whether a session is stored', async () => {
  const { getSession: has } = await load()
  getSession.mockResolvedValue({ data: { session: { access_token: 'x' } }, error: null })
  expect(await has()).toBe(true)
  getSession.mockResolvedValue({ data: { session: null }, error: null })
  expect(await has()).toBe(false)
})

test('E16-REQ-02 requestSignInLink asks for an email link returning to the given URL', async () => {
  signInWithOtp.mockResolvedValue({ data: {}, error: null })
  const { requestSignInLink } = await load()
  await requestSignInLink('a@b.co', 'http://localhost:5173/join/t1')
  expect(signInWithOtp).toHaveBeenCalledWith({
    email: 'a@b.co',
    options: { emailRedirectTo: 'http://localhost:5173/join/t1' },
  })
})

test('E16-REQ-02 a failed link request rejects', async () => {
  signInWithOtp.mockResolvedValue({ data: {}, error: new Error('rate') })
  const { requestSignInLink } = await load()
  await expect(requestSignInLink('a@b.co', 'http://x')).rejects.toThrow('Could not send the sign-in link')
})

test('onAuthChange reports signed in or out and unsubscribes', async () => {
  const unsubscribe = vi.fn()
  onAuthStateChange.mockReturnValue({ data: { subscription: { unsubscribe } } })
  const { onAuthChange } = await load()
  const cb = vi.fn()
  const off = onAuthChange(cb)
  const handler = onAuthStateChange.mock.calls[0][0]
  handler('SIGNED_IN', { access_token: 'x' })
  handler('SIGNED_OUT', null)
  expect(cb.mock.calls).toEqual([[true], [false]])
  off()
  expect(unsubscribe).toHaveBeenCalled()
})

test('getUserId reads the session user and rejects without one', async () => {
  const { getUserId } = await load()
  getSession.mockResolvedValue({ data: { session: { user: { id: 'u1' } } }, error: null })
  expect(await getUserId()).toBe('u1')
  getSession.mockResolvedValue({ data: { session: null }, error: null })
  await expect(getUserId()).rejects.toThrow('Could not read the session')
})

test('listMembers selects id, name and user for the table and returns them in order', async () => {
  eq.mockResolvedValue({
    data: [
      { id: 'm1', display_name: 'Borkur', user_id: 'u1' },
      { id: 'm2', display_name: 'Ayla', user_id: 'u2' },
    ],
    error: null,
  })
  const { listMembers } = await load()
  expect(await listMembers('t1')).toEqual([
    { id: 'm1', name: 'Borkur', userId: 'u1' },
    { id: 'm2', name: 'Ayla', userId: 'u2' },
  ])
  expect(from).toHaveBeenCalledWith('member')
  expect(select).toHaveBeenCalledWith('id, display_name, user_id')
  expect(eq).toHaveBeenCalledWith('game_table_id', 't1')
})

test('a members read error rejects', async () => {
  eq.mockResolvedValue({ data: null, error: new Error('x') })
  const { listMembers } = await load()
  await expect(listMembers('t1')).rejects.toThrow('Could not load the members list')
})

test('findMyTable returns null and never signs in when there is no session', async () => {
  getSession.mockResolvedValue({ data: { session: null }, error: null })
  const { findMyTable } = await load()
  expect(await findMyTable()).toBeNull()
  expect(signInAnonymously).not.toHaveBeenCalled()
  expect(from).not.toHaveBeenCalled()
})

test('findMyTable reads the member row for the stored session user', async () => {
  getSession.mockResolvedValue({ data: { session: { user: { id: 'u1' } } }, error: null })
  eq.mockReturnValue({ order })
  order.mockResolvedValue({
    data: [{ game_table_id: 't1', game_table: { id: 't1', name: "Dragon's Rest" } }],
    error: null,
  })
  const { findMyTable } = await load()
  expect(await findMyTable()).toEqual({ id: 't1', name: "Dragon's Rest" })
  expect(from).toHaveBeenCalledWith('member')
  expect(eq).toHaveBeenCalledWith('user_id', 'u1')
  expect(order).toHaveBeenCalledWith('created_at', { ascending: true })
  expect(signInAnonymously).not.toHaveBeenCalled()
})

test('findMyTable returns null for a session with no membership', async () => {
  getSession.mockResolvedValue({ data: { session: { user: { id: 'u1' } } }, error: null })
  eq.mockReturnValue({ order })
  order.mockResolvedValue({ data: [], error: null })
  const { findMyTable } = await load()
  expect(await findMyTable()).toBeNull()
})

test('findMyTable throws when the read fails', async () => {
  getSession.mockResolvedValue({ data: { session: { user: { id: 'u1' } } }, error: null })
  eq.mockReturnValue({ order })
  order.mockResolvedValue({ data: null, error: new Error('x') })
  const { findMyTable } = await load()
  await expect(findMyTable()).rejects.toThrow('Could not load your table')
})

test('listMessages reads the newest table messages, oldest first, with sender names', async () => {
  const limit = vi.fn()
  const eq2 = vi.fn()
  eq.mockReturnValue({ eq: eq2 })
  eq2.mockReturnValue({ order })
  order.mockReturnValue({ limit })
  limit.mockResolvedValue({
    data: [
      { id: '3', body: 'pizza?', created_at: 'c3', relevance: 'dropped', member: { display_name: 'Ayla' } },
      { id: '2', body: 'yo', created_at: 'c2', relevance: null, npc_name: 'Mara', member: null },
      { id: '1', body: 'hi', created_at: 'c1', relevance: 'kept', member: { display_name: 'Ayla' } },
    ],
    error: null,
  })
  const { listMessages } = await load()
  const out = await listMessages('t1')
  expect(from).toHaveBeenCalledWith('message')
  expect(select).toHaveBeenCalledWith(
    'id, body, created_at, relevance, npc_name, member:member!member_id(display_name)',
  )
  expect(eq).toHaveBeenCalledWith('game_table_id', 't1')
  expect(eq2).toHaveBeenCalledWith('scope', 'table')
  expect(order).toHaveBeenCalledWith('created_at', { ascending: false })
  expect(limit).toHaveBeenCalledWith(1000)
  expect(out.map((m) => m.id)).toEqual(['1', '2', '3'])
  expect(out.map((m) => m.sender)).toEqual(['Ayla', '', 'Ayla'])
  // only the dropped marker counts; kept and null (rows from before the judge) read as normal
  expect(out.map((m) => m.dropped)).toEqual([false, false, true])
  expect(out.map((m) => m.npcName)).toEqual([null, 'Mara', null])
  expect(out.map((m) => m.fromDm)).toEqual([false, true, false])
})

test('listMessages throws on a read error', async () => {
  const eq2 = vi.fn().mockReturnValue({
    order: vi.fn().mockReturnValue({ limit: vi.fn().mockResolvedValue({ data: null, error: new Error('x') }) }),
  })
  eq.mockReturnValue({ eq: eq2 })
  const { listMessages } = await load()
  await expect(listMessages('t1')).rejects.toThrow('Could not load the messages')
})

test('listWhispers reads members and dm_only scopes with sender and recipient names', async () => {
  const inFn = vi.fn()
  const limit = vi.fn()
  eq.mockReturnValue({ in: inFn })
  inFn.mockReturnValue({ order })
  order.mockReturnValue({ limit })
  limit.mockResolvedValue({
    data: [
      { id: '2', body: 'dm', created_at: 'c2', member: { display_name: 'Ayla' }, message_recipient: [] },
      {
        id: '1',
        body: 'hi',
        created_at: 'c1',
        member: null,
        message_recipient: [{ member: { display_name: 'Bea' } }, { member: null }],
      },
    ],
    error: null,
  })
  const { listWhispers } = await load()
  const out = await listWhispers('t1')
  expect(from).toHaveBeenCalledWith('message')
  expect(select).toHaveBeenCalledWith(
    'id, body, created_at, member:member!member_id(display_name), message_recipient(member(display_name))',
  )
  expect(eq).toHaveBeenCalledWith('game_table_id', 't1')
  expect(inFn).toHaveBeenCalledWith('scope', ['members', 'dm_only'])
  expect(out.map((w) => w.id)).toEqual(['1', '2'])
  expect(out[0]).toMatchObject({ sender: '', recipients: ['Bea', ''] })
  expect(out[1]).toMatchObject({ sender: 'Ayla', recipients: [] })
})

test('listWhispers throws on a read error', async () => {
  eq.mockReturnValue({
    in: () => ({ order: () => ({ limit: () => Promise.resolve({ data: null, error: new Error('x') }) }) }),
  })
  const { listWhispers } = await load()
  await expect(listWhispers('t1')).rejects.toThrow('Could not load the whispers')
})

test('getTable reads name and the turn flag', async () => {
  const single = vi.fn().mockResolvedValue({ data: { name: 'T', dm_turn_started: true, created_by: 'u1' }, error: null })
  eq.mockReturnValue({ single })
  const { getTable } = await load()
  expect(await getTable('t1')).toEqual({ name: 'T', dm_turn_started: true, created_by: 'u1' })
  expect(from).toHaveBeenCalledWith('game_table')
  expect(select).toHaveBeenCalledWith('name, dm_turn_started, created_by')
  expect(eq).toHaveBeenCalledWith('id', 't1')
})

test.each([
  ['an error', { data: null, error: new Error('x') }],
  ['an empty result', { data: null, error: null }],
])('getTable throws on %s', async (_l, result) => {
  eq.mockReturnValue({ single: vi.fn().mockResolvedValue(result) })
  const { getTable } = await load()
  await expect(getTable('t1')).rejects.toThrow('Could not load the table')
})

test('subscribeTable registers its filters, signals changes and unsubscribes', async () => {
  on.mockReturnValue(fakeChannel)
  subscribe.mockReturnValue(fakeChannel)
  const { subscribeTable } = await load()
  const onChange = vi.fn()
  const off = subscribeTable('t1', onChange)
  expect(channel).toHaveBeenCalledWith('table-t1')
  expect(on).toHaveBeenCalledWith(
    'postgres_changes',
    { event: 'INSERT', schema: 'public', table: 'message', filter: 'game_table_id=eq.t1' },
    expect.any(Function),
  )
  expect(on).toHaveBeenCalledWith(
    'postgres_changes',
    { event: 'UPDATE', schema: 'public', table: 'message', filter: 'game_table_id=eq.t1' },
    expect.any(Function),
  )
  expect(on).toHaveBeenCalledWith(
    'postgres_changes',
    { event: 'UPDATE', schema: 'public', table: 'game_table', filter: 'id=eq.t1' },
    expect.any(Function),
  )
  expect(on).toHaveBeenCalledWith(
    'postgres_changes',
    { event: '*', schema: 'public', table: 'side_chat_question', filter: 'game_table_id=eq.t1' },
    expect.any(Function),
  )
  for (const table of ['character', 'game_session']) {
    expect(on).toHaveBeenCalledWith(
      'postgres_changes',
      { event: '*', schema: 'public', table, filter: 'game_table_id=eq.t1' },
      expect.any(Function),
    )
  }
  expect(subscribe).toHaveBeenCalled()
  for (const call of on.mock.calls) call[2]({ new: {} })
  expect(onChange).toHaveBeenCalledTimes(6)
  // each (re)connect re-reads; other statuses do not
  const status = subscribe.mock.calls[0][0]
  status('CHANNEL_ERROR')
  expect(onChange).toHaveBeenCalledTimes(6)
  status('SUBSCRIBED')
  expect(onChange).toHaveBeenCalledTimes(7)
  off()
  expect(removeChannel).toHaveBeenCalledWith(fakeChannel)
})

test('listSideChat reads the table side chat oldest first with the speaker user id', async () => {
  const limit = vi.fn()
  eq.mockReturnValue({ order })
  order.mockReturnValue({ limit })
  limit.mockResolvedValue({
    data: [
      { id: '2', body: 'b', created_at: 'c2', answer: true, speaker: { user_id: 'u1' } },
      { id: '1', body: 'a', created_at: 'c1', answer: null, speaker: null },
    ],
    error: null,
  })
  const { listSideChat } = await load()
  const out = await listSideChat('t1')
  expect(from).toHaveBeenCalledWith('side_chat_question')
  expect(eq).toHaveBeenCalledWith('game_table_id', 't1')
  expect(out.map((q) => q.id)).toEqual(['1', '2'])
  expect(out[0]).toMatchObject({ speakerUserId: '', answer: null })
  expect(out[1]).toMatchObject({ speakerUserId: 'u1', answer: true })
})

test('listSideChat throws on a read error', async () => {
  eq.mockReturnValue({ order: () => ({ limit: () => Promise.resolve({ data: null, error: new Error('x') }) }) })
  const { listSideChat } = await load()
  await expect(listSideChat('t1')).rejects.toThrow('Could not load the side chat')
})
