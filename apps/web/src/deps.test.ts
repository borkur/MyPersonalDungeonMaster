import { beforeEach, expect, test, vi } from 'vitest'

vi.mock('./api', () => ({ createTable: vi.fn(), joinTable: vi.fn(), sendMessage: vi.fn(), startDmTurn: vi.fn() }))
vi.mock('./session', () => ({ getAccessToken: vi.fn(), listMembers: vi.fn(), findMyTable: vi.fn(),
  listMessages: vi.fn(), getTable: vi.fn(), subscribeTable: vi.fn() }))

import * as api from './api'
import * as session from './session'
import { liveDeps } from './deps'

beforeEach(() => {
  vi.clearAllMocks()
  vi.mocked(session.getAccessToken).mockResolvedValue('tok')
})

test('joinTable passes table id, name and the token in the right order', async () => {
  await liveDeps.joinTable('t1', 'Ayla')
  expect(api.joinTable).toHaveBeenCalledWith('t1', 'Ayla', 'tok')
})

test('createTable passes the name and the token', async () => {
  await liveDeps.createTable('Dragon')
  expect(api.createTable).toHaveBeenCalledWith('Dragon', 'tok')
})

test('ensureSession fetches a token', async () => {
  await liveDeps.ensureSession()
  expect(session.getAccessToken).toHaveBeenCalledTimes(1)
})

test('listMembers reads through the session module', async () => {
  vi.mocked(session.listMembers).mockResolvedValue(['A'])
  expect(await liveDeps.listMembers('t1')).toEqual(['A'])
})

test('findMyTable reads through the session module', async () => {
  vi.mocked(session.findMyTable).mockResolvedValue({ id: 't1', name: 'T' })
  expect(await liveDeps.findMyTable()).toEqual({ id: 't1', name: 'T' })
})

test('sendMessage and startDmTurn pass the table id and the token', async () => {
  await liveDeps.sendMessage('t1', 'hi')
  expect(api.sendMessage).toHaveBeenCalledWith('t1', 'hi', 'tok')
  await liveDeps.startDmTurn('t1')
  expect(api.startDmTurn).toHaveBeenCalledWith('t1', 'tok')
})
