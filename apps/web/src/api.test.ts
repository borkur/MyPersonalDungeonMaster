import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { ApiError, NetworkError, createTable, endSession, getJoinLink, getJoinTarget, joinTable, revokeJoinLink, setCharacter, setTableClosed, startSession } from './api'

const json = (status: number, body: unknown) =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })

beforeEach(() => {
  vi.stubEnv('VITE_DM_URL', 'http://dm.test/')
})
afterEach(() => {
  vi.unstubAllEnvs()
  vi.unstubAllGlobals()
})

test('createTable posts the name with the bearer token and strips a trailing slash', async () => {
  const fetchMock = vi.fn().mockResolvedValue(json(201, { table_id: 't1', name: 'x', join_link: 'l' }))
  vi.stubGlobal('fetch', fetchMock)
  const out = await createTable('x', 'tok')
  expect(out.table_id).toBe('t1')
  const [url, init] = fetchMock.mock.calls[0]
  expect(url).toBe('http://dm.test/tables')
  expect(init.method).toBe('POST')
  expect(init.headers.Authorization).toBe('Bearer tok')
  expect(JSON.parse(init.body)).toEqual({ name: 'x' })
})

test('joinTable posts display_name to the join path with the link token', async () => {
  const fetchMock = vi.fn().mockResolvedValue(json(200, {}))
  vi.stubGlobal('fetch', fetchMock)
  await joinTable('lt1', 'Ayla', 'tok')
  const [url, init] = fetchMock.mock.calls[0]
  expect(url).toBe('http://dm.test/join/lt1')
  expect(JSON.parse(init.body)).toEqual({ display_name: 'Ayla' })
})

test('getJoinTarget GETs the join path with the bearer token and no body', async () => {
  const fetchMock = vi.fn().mockResolvedValue(json(200, { name: 'Hollow Keep' }))
  vi.stubGlobal('fetch', fetchMock)
  expect(await getJoinTarget('lt1', 'tok')).toEqual({ name: 'Hollow Keep' })
  const [url, init] = fetchMock.mock.calls[0]
  expect(url).toBe('http://dm.test/join/lt1')
  expect(init.method).toBe('GET')
  expect(init.headers.Authorization).toBe('Bearer tok')
  expect(init.body).toBeUndefined()
})

test('an error body becomes an ApiError with the service code', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(json(404, { error: { code: 'invalid_link', message: 'm' } })))
  await expect(joinTable('t1', 'A', 'tok')).rejects.toMatchObject({
    status: 404,
    code: 'invalid_link',
    message: 'm',
  })
  await expect(joinTable('t1', 'A', 'tok')).rejects.toBeInstanceOf(ApiError)
})

test('a non-JSON error body becomes ApiError http_error', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response('<html>', { status: 502 })))
  await expect(createTable('x', 'tok')).rejects.toMatchObject({ status: 502, code: 'http_error' })
})

test('a rejected fetch becomes NetworkError', async () => {
  vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('failed')))
  await expect(createTable('x', 'tok')).rejects.toBeInstanceOf(NetworkError)
})

test('link endpoints post to the creator paths', async () => {
  const fetchMock = vi.fn().mockImplementation(async () => json(200, { join_link: 'l', closed: false }))
  vi.stubGlobal('fetch', fetchMock)
  await getJoinLink('t1', 'tok')
  await revokeJoinLink('t1', 'tok')
  await setTableClosed('t1', true, 'tok')
  await setTableClosed('t1', false, 'tok')
  expect(fetchMock.mock.calls.map((c) => c[0])).toEqual([
    'http://dm.test/tables/t1/join-link',
    'http://dm.test/tables/t1/join-link/revoke',
    'http://dm.test/tables/t1/close',
    'http://dm.test/tables/t1/open',
  ])
})

test('sendWhisper posts the text and recipient ids to the whispers path', async () => {
  const fetchMock = vi.fn().mockResolvedValue(json(201, { message_id: 'm', scope: 'members' }))
  vi.stubGlobal('fetch', fetchMock)
  const { sendWhisper } = await import('./api')
  await sendWhisper('t 1', 'psst', ['a', 'b'], 'tok')
  const [url, init] = fetchMock.mock.calls[0]
  expect(url).toBe('http://dm.test/tables/t%201/whispers')
  expect(init.headers.Authorization).toBe('Bearer tok')
  expect(JSON.parse(init.body)).toEqual({ body: 'psst', recipient_ids: ['a', 'b'] })
})

test('answerSideChat posts the answer to the question path and surfaces 409 and 403 codes', async () => {
  const fetchMock = vi
    .fn()
    .mockResolvedValueOnce(json(200, { question_id: 'q', relevant: true, answered_at: 'x' }))
    .mockResolvedValueOnce(json(409, { error: { code: 'already_answered', message: 'm' } }))
    .mockResolvedValueOnce(json(403, { error: { code: 'not_speaker', message: 'm' } }))
  vi.stubGlobal('fetch', fetchMock)
  const { answerSideChat } = await import('./api')
  await answerSideChat('t 1', 'q1', true, 'tok')
  const [url, init] = fetchMock.mock.calls[0]
  expect(url).toBe('http://dm.test/tables/t%201/side-chat/q1/answer')
  expect(init.headers.Authorization).toBe('Bearer tok')
  expect(JSON.parse(init.body)).toEqual({ relevant: true })
  await expect(answerSideChat('t1', 'q1', false, 'tok')).rejects.toMatchObject({ status: 409, code: 'already_answered' })
  await expect(answerSideChat('t1', 'q1', false, 'tok')).rejects.toMatchObject({ status: 403, code: 'not_speaker' })
})

describe('character and session calls', () => {
  it('PUTs the character and POSTs the session with the bearer token', async () => {
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, json: async () => ({}) })
    vi.stubGlobal('fetch', fetchMock)
    await setCharacter('t 1', 'Thorin', 'A dwarf', 'tok')
    await startSession('t 1', 'tok')
    const [put, post] = fetchMock.mock.calls
    expect(put[0]).toMatch(/\/tables\/t%201\/character$/)
    expect(put[1].method).toBe('PUT')
    expect(JSON.parse(put[1].body)).toEqual({ name: 'Thorin', line: 'A dwarf' })
    expect(put[1].headers.Authorization).toBe('Bearer tok')
    expect(post[0]).toMatch(/\/tables\/t%201\/session$/)
    expect(post[1].method).toBe('POST')
  })

  it('POSTs the end of a session with the bearer token', async () => {
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, json: async () => ({}) })
    vi.stubGlobal('fetch', fetchMock)
    await endSession('t 1', 'tok')
    const [post] = fetchMock.mock.calls
    expect(post[0]).toMatch(/\/tables\/t%201\/session\/end$/)
    expect(post[1].method).toBe('POST')
    expect(post[1].headers.Authorization).toBe('Bearer tok')
  })
})
