import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { vi } from 'vitest'
import { App } from './App'
import { ApiError, NetworkError } from './api'
import type { Deps } from './deps'

function makeDeps(over: Partial<Deps> = {}): Deps {
  return {
    ensureSession: vi.fn().mockResolvedValue(undefined),
    createTable: vi.fn().mockResolvedValue({
      table_id: 't1',
      name: "Dragon's Rest",
      join_link: 'http://localhost:5173/join/t1',
    }),
    joinTable: vi.fn().mockResolvedValue(undefined),
    listMembers: vi.fn().mockResolvedValue(['Borkur', 'Ayla']),
    ...over,
  }
}

describe('create', () => {
  it('E01-REQ-02 shows the join link after creating', async () => {
    const deps = makeDeps()
    render(<App deps={deps} path="/" />)
    await userEvent.type(screen.getByLabelText('Table name'), "Dragon's Rest")
    await userEvent.click(screen.getByRole('button', { name: 'Create table' }))
    expect(await screen.findByText('http://localhost:5173/join/t1')).toBeInTheDocument()
    expect(deps.createTable).toHaveBeenCalledWith("Dragon's Rest")
  })

  it('E01-REQ-02 a second create resets the name form and members list', async () => {
    const deps = makeDeps({
      createTable: vi
        .fn()
        .mockResolvedValueOnce({ table_id: 't1', name: 'A', join_link: 'http://localhost:5173/join/t1' })
        .mockResolvedValueOnce({ table_id: 't2', name: 'B', join_link: 'http://localhost:5173/join/t2' }),
    })
    render(<App deps={deps} path="/" />)
    await userEvent.type(screen.getByLabelText('Table name'), 'A')
    await userEvent.click(screen.getByRole('button', { name: 'Create table' }))
    await userEvent.type(await screen.findByLabelText('Display name'), 'Ayla')
    await userEvent.click(screen.getByRole('button', { name: 'Join' }))
    expect(await screen.findByText('Borkur')).toBeInTheDocument()
    await userEvent.clear(screen.getByLabelText('Table name'))
    await userEvent.type(screen.getByLabelText('Table name'), 'B')
    await userEvent.click(screen.getByRole('button', { name: 'Create table' }))
    expect(await screen.findByText('http://localhost:5173/join/t2')).toBeInTheDocument()
    expect(screen.queryByText('Borkur')).not.toBeInTheDocument()
    expect(screen.getByLabelText('Display name')).toHaveValue('')
  })

  it('E01-REQ-02 shows the error and no link on failure', async () => {
    const deps = makeDeps({
      createTable: vi.fn().mockRejectedValue(new ApiError(503, 'storage_unavailable', 'Storage is unavailable.')),
    })
    render(<App deps={deps} path="/" />)
    await userEvent.type(screen.getByLabelText('Table name'), 'x')
    await userEvent.click(screen.getByRole('button', { name: 'Create table' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Storage is unavailable.')
    expect(screen.queryByText(/Share this link/)).not.toBeInTheDocument()
  })
})

describe('join', () => {
  it('E01-REQ-03 signs in, prompts for a name, then lists members', async () => {
    const deps = makeDeps()
    render(<App deps={deps} path="/join/t1" />)
    await userEvent.type(await screen.findByLabelText('Display name'), 'Ayla')
    await userEvent.click(screen.getByRole('button', { name: 'Join' }))
    expect(await screen.findByText('Borkur')).toBeInTheDocument()
    expect(screen.getByText('Ayla')).toBeInTheDocument()
    expect(deps.ensureSession).toHaveBeenCalled()
    expect(deps.joinTable).toHaveBeenCalledWith('t1', 'Ayla')
  })

  it.each([['empty', ''], ['51 characters', 'a'.repeat(51)]])(
    'E01-REQ-04 rejects an %s name without a request',
    async (_l, value) => {
      const deps = makeDeps()
      render(<App deps={deps} path="/join/t1" />)
      const input = await screen.findByLabelText('Display name')
      if (value) await userEvent.type(input, value)
      await userEvent.click(screen.getByRole('button', { name: 'Join' }))
      expect(await screen.findByRole('alert')).toBeInTheDocument()
      expect(deps.joinTable).not.toHaveBeenCalled()
    },
  )

  it('E01-REQ-05 shows invalid-link error and no members list on 404', async () => {
    const deps = makeDeps({
      joinTable: vi.fn().mockRejectedValue(new ApiError(404, 'table_not_found', 'No table matches this link.')),
    })
    render(<App deps={deps} path="/join/nope" />)
    await userEvent.type(await screen.findByLabelText('Display name'), 'Ayla')
    await userEvent.click(screen.getByRole('button', { name: 'Join' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('not valid')
    expect(screen.queryByRole('list')).not.toBeInTheDocument()
    expect(deps.listMembers).not.toHaveBeenCalled()
  })

  it('E01-REQ-05 keeps the entered name when the service is down', async () => {
    const deps = makeDeps({ joinTable: vi.fn().mockRejectedValue(new NetworkError()) })
    render(<App deps={deps} path="/join/t1" />)
    await userEvent.type(await screen.findByLabelText('Display name'), 'Ayla')
    await userEvent.click(screen.getByRole('button', { name: 'Join' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Could not reach')
    expect(screen.getByLabelText('Display name')).toHaveValue('Ayla')
    expect(screen.getByRole('button', { name: 'Join' })).toBeEnabled()
  })
})
