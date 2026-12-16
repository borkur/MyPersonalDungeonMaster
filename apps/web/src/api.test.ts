import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { ApiError, NetworkError, createTable, joinTable } from './api'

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

test('joinTable posts display_name to the table members path', async () => {
  const fetchMock = vi.fn().mockResolvedValue(json(200, {}))
  vi.stubGlobal('fetch', fetchMock)
  await joinTable('t1', 'Ayla', 'tok')
  const [url, init] = fetchMock.mock.calls[0]
  expect(url).toBe('http://dm.test/tables/t1/members')
  expect(JSON.parse(init.body)).toEqual({ display_name: 'Ayla' })
})

test('an error body becomes an ApiError with the service code', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(json(404, { error: { code: 'table_not_found', message: 'm' } })))
  await expect(joinTable('t1', 'A', 'tok')).rejects.toMatchObject({
    status: 404,
    code: 'table_not_found',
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
