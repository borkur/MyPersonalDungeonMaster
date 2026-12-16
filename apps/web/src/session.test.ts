import { beforeEach, expect, test, vi } from 'vitest'

const getSession = vi.fn()
const signInAnonymously = vi.fn()
const eq = vi.fn()
const select = vi.fn(() => ({ eq }))
const from = vi.fn(() => ({ select }))

vi.mock('@supabase/supabase-js', () => ({
  createClient: () => ({ auth: { getSession, signInAnonymously }, from }),
}))

async function load() {
  vi.resetModules()
  return import('./session')
}

beforeEach(() => {
  vi.clearAllMocks()
})

test('reuses an existing session without signing in', async () => {
  getSession.mockResolvedValue({ data: { session: { access_token: 'old' } }, error: null })
  const { getAccessToken } = await load()
  expect(await getAccessToken()).toBe('old')
  expect(signInAnonymously).not.toHaveBeenCalled()
})

test('signs in anonymously once when there is no session', async () => {
  getSession.mockResolvedValue({ data: { session: null }, error: null })
  signInAnonymously.mockResolvedValue({ data: { session: { access_token: 'new' } }, error: null })
  const { getAccessToken } = await load()
  expect(await getAccessToken()).toBe('new')
  expect(signInAnonymously).toHaveBeenCalledTimes(1)
})

test('two concurrent calls make a single sign-in', async () => {
  getSession.mockResolvedValue({ data: { session: null }, error: null })
  signInAnonymously.mockResolvedValue({ data: { session: { access_token: 'new' } }, error: null })
  const { getAccessToken } = await load()
  const [a, b] = await Promise.all([getAccessToken(), getAccessToken()])
  expect([a, b]).toEqual(['new', 'new'])
  expect(signInAnonymously).toHaveBeenCalledTimes(1)
})

test('a session read error does not create a new anonymous user', async () => {
  getSession.mockResolvedValue({ data: { session: null }, error: new Error('storage') })
  const { getAccessToken } = await load()
  await expect(getAccessToken()).rejects.toThrow('Could not read the session')
  expect(signInAnonymously).not.toHaveBeenCalled()
})

test('a failed sign-in rejects', async () => {
  getSession.mockResolvedValue({ data: { session: null }, error: null })
  signInAnonymously.mockResolvedValue({ data: { session: null }, error: new Error('x') })
  const { getAccessToken } = await load()
  await expect(getAccessToken()).rejects.toThrow('Could not start a session')
})

test('listMembers selects display_name for the table and returns names in order', async () => {
  eq.mockResolvedValue({ data: [{ display_name: 'Borkur' }, { display_name: 'Ayla' }], error: null })
  const { listMembers } = await load()
  expect(await listMembers('t1')).toEqual(['Borkur', 'Ayla'])
  expect(from).toHaveBeenCalledWith('member')
  expect(select).toHaveBeenCalledWith('display_name')
  expect(eq).toHaveBeenCalledWith('game_table_id', 't1')
})

test('a members read error rejects', async () => {
  eq.mockResolvedValue({ data: null, error: new Error('x') })
  const { listMembers } = await load()
  await expect(listMembers('t1')).rejects.toThrow('Could not load the members list')
})
