import { beforeEach, expect, test, vi } from 'vitest'

vi.mock('./api', () => ({ createTable: vi.fn(), joinTable: vi.fn(), getJoinTarget: vi.fn(), getJoinLink: vi.fn(), revokeJoinLink: vi.fn(), setTableClosed: vi.fn(), sendMessage: vi.fn(), sendWhisper: vi.fn(), startDmTurn: vi.fn(), answerSideChat: vi.fn(), setCharacter: vi.fn(), startSession: vi.fn(), endSession: vi.fn(), listAdminTables: vi.fn(), getAdminTable: vi.fn() }))
vi.mock('./session', () => ({ getAccessToken: vi.fn(), listMembers: vi.fn(), findMyTable: vi.fn(),
  listMessages: vi.fn(), listCharacters: vi.fn(), hasOpenSession: vi.fn(), listWhispers: vi.fn(), listSideChat: vi.fn(), getTable: vi.fn(), getUserId: vi.fn(), subscribeTable: vi.fn(),
  getSession: vi.fn(), requestSignInLink: vi.fn(), onAuthChange: vi.fn() }))

import * as api from './api'
import * as session from './session'
import { liveDeps } from './deps'

beforeEach(() => {
  vi.clearAllMocks()
  vi.mocked(session.getAccessToken).mockResolvedValue('tok')
})

test('getJoinTarget passes link token and access token, and returns the name', async () => {
  vi.mocked(api.getJoinTarget).mockResolvedValue({ name: 'Hollow Keep' })
  expect(await liveDeps.getJoinTarget('lt')).toBe('Hollow Keep')
  expect(api.getJoinTarget).toHaveBeenCalledWith('lt', 'tok')
})

test('joinTable passes link token, name and the access token, and returns the table id', async () => {
  vi.mocked(api.joinTable).mockResolvedValue({ table_id: 't9' })
  expect(await liveDeps.joinTable('lt', 'Ayla')).toBe('t9')
  expect(api.joinTable).toHaveBeenCalledWith('lt', 'Ayla', 'tok')
})

test('link management passes the table id and the access token', async () => {
  await liveDeps.getJoinLink('t1')
  await liveDeps.revokeJoinLink('t1')
  await liveDeps.setTableClosed('t1', true)
  expect(api.getJoinLink).toHaveBeenCalledWith('t1', 'tok')
  expect(api.revokeJoinLink).toHaveBeenCalledWith('t1', 'tok')
  expect(api.setTableClosed).toHaveBeenCalledWith('t1', true, 'tok')
})

test('createTable passes the name and the token', async () => {
  await liveDeps.createTable('Dragon')
  expect(api.createTable).toHaveBeenCalledWith('Dragon', 'tok')
})

test('the sign-in members are the session module', () => {
  expect(liveDeps.getSession).toBe(session.getSession)
  expect(liveDeps.requestSignInLink).toBe(session.requestSignInLink)
  expect(liveDeps.onAuthChange).toBe(session.onAuthChange)
})

test('listMembers reads through the session module', async () => {
  vi.mocked(session.listMembers).mockResolvedValue([{ id: 'm', name: 'A', userId: 'u' }])
  expect(await liveDeps.listMembers('t1')).toEqual([{ id: 'm', name: 'A', userId: 'u' }])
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

test('sendWhisper passes the table id, text, recipient ids and the token', async () => {
  await liveDeps.sendWhisper('t1', 'psst', ['m2'])
  expect(api.sendWhisper).toHaveBeenCalledWith('t1', 'psst', ['m2'], 'tok')
})

test('answerSideChat passes the table id, question id, answer and the token', async () => {
  await liveDeps.answerSideChat('t1', 'q1', true)
  expect(api.answerSideChat).toHaveBeenCalledWith('t1', 'q1', true, 'tok')
})

test('setCharacter and startSession pass the table id and the access token', async () => {
  await liveDeps.setCharacter('t1', 'Thorin', 'A dwarf')
  await liveDeps.startSession('t1')
  expect(api.setCharacter).toHaveBeenCalledWith('t1', 'Thorin', 'A dwarf', 'tok')
  expect(api.startSession).toHaveBeenCalledWith('t1', 'tok')
})

test('endSession passes the table id and the access token', async () => {
  await liveDeps.endSession('t1')
  expect(api.endSession).toHaveBeenCalledWith('t1', 'tok')
})

test('admin calls pass the table id and the access token', async () => {
  await liveDeps.listAdminTables()
  await liveDeps.getAdminTable('t1')
  expect(api.listAdminTables).toHaveBeenCalledWith('tok')
  expect(api.getAdminTable).toHaveBeenCalledWith('t1', 'tok')
})
