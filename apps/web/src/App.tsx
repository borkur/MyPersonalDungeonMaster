import { useEffect, useState } from 'react'
import { ApiError } from './api'
import type { Deps } from './deps'

export function errorMessage(e: unknown): string {
  if (e instanceof ApiError && e.code === 'table_not_found') {
    return 'This join link is not valid.'
  }
  return e instanceof Error ? e.message : 'Something went wrong.'
}

export function validName(raw: string, max: number): string | null {
  const name = raw.trim()
  return name.length >= 1 && name.length <= max ? name : null
}

function JoinPanel({ tableId, deps }: { tableId: string; deps: Deps }) {
  const [name, setName] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [invalid, setInvalid] = useState(false)
  const [members, setMembers] = useState<string[] | null>(null)
  const [busy, setBusy] = useState(false)

  async function submit(e: React.FormEvent) {
    e.preventDefault()
    const clean = validName(name, 50)
    if (!clean) {
      setError('Enter a display name of 1 to 50 characters.')
      return
    }
    setError(null)
    setBusy(true)
    try {
      await deps.joinTable(tableId, clean)
      setMembers(await deps.listMembers(tableId))
      setInvalid(false)
    } catch (err) {
      setInvalid(err instanceof ApiError && err.code === 'table_not_found')
      setError(errorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <div>
      <form onSubmit={submit}>
        <label>
          Display name
          <input value={name} onChange={(e) => setName(e.target.value)} />
        </label>
        <button type="submit" disabled={busy || invalid}>
          Join
        </button>
      </form>
      {error && <p role="alert">{error}</p>}
      {members && !invalid && (
        <ul aria-label="Members">
          {members.map((m, i) => (
            <li key={i}>{m || '(unnamed)'}</li>
          ))}
        </ul>
      )}
    </div>
  )
}

function CreateScreen({ deps }: { deps: Deps }) {
  const [name, setName] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [created, setCreated] = useState<{ table_id: string; join_link: string } | null>(null)

  async function submit(e: React.FormEvent) {
    e.preventDefault()
    const clean = validName(name, 100)
    if (!clean) {
      setError('Enter a table name of 1 to 100 characters.')
      return
    }
    setError(null)
    setBusy(true)
    try {
      setCreated(await deps.createTable(clean))
    } catch (err) {
      setCreated(null)
      setError(errorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <main>
      <h1>Create a table</h1>
      <form onSubmit={submit}>
        <label>
          Table name
          <input value={name} onChange={(e) => setName(e.target.value)} />
        </label>
        <button type="submit" disabled={busy}>
          Create table
        </button>
      </form>
      {error && <p role="alert">{error}</p>}
      {created && (
        <section>
          <p>
            Share this link: <a href={created.join_link}>{created.join_link}</a>
          </p>
          <h2>Your name at the table</h2>
          <JoinPanel key={created.table_id} tableId={created.table_id} deps={deps} />
        </section>
      )}
    </main>
  )
}

function JoinScreen({ tableId, deps }: { tableId: string; deps: Deps }) {
  const [ready, setReady] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    deps.ensureSession().then(
      () => setReady(true),
      (e) => setError(errorMessage(e)),
    )
  }, [deps])

  return (
    <main>
      <h1>Join a table</h1>
      {error && <p role="alert">{error}</p>}
      {ready && <JoinPanel tableId={tableId} deps={deps} />}
    </main>
  )
}

type RootState =
  | { kind: 'loading' }
  | { kind: 'create' }
  | { kind: 'table'; name: string; members: string[] }
  | { kind: 'error'; message: string }

function RootScreen({ deps }: { deps: Deps }) {
  const [state, setState] = useState<RootState>({ kind: 'loading' })
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    let cancelled = false
    setState({ kind: 'loading' })
    ;(async () => {
      try {
        const table = await deps.findMyTable()
        if (!table) return cancelled || setState({ kind: 'create' })
        const members = await deps.listMembers(table.id)
        if (!cancelled) setState({ kind: 'table', name: table.name, members })
      } catch (e) {
        if (!cancelled) setState({ kind: 'error', message: errorMessage(e) })
      }
    })()
    return () => {
      cancelled = true
    }
  }, [deps, attempt])

  if (state.kind === 'create') return <CreateScreen deps={deps} />
  return (
    <main>
      {state.kind === 'loading' && <p>Loading your table...</p>}
      {state.kind === 'error' && (
        <>
          <p role="alert">{state.message}</p>
          <button type="button" onClick={() => setAttempt((n) => n + 1)}>
            Retry
          </button>
        </>
      )}
      {state.kind === 'table' && (
        <>
          <h1>{state.name}</h1>
          <ul aria-label="Members">
            {state.members.map((m, i) => (
              <li key={i}>{m || '(unnamed)'}</li>
            ))}
          </ul>
        </>
      )}
    </main>
  )
}

export function App({ deps, path }: { deps: Deps; path?: string }) {
  const current = path ?? window.location.pathname
  const match = current.match(/^\/join\/([^/]+)\/?$/)
  return match ? <JoinScreen tableId={decodeURIComponent(match[1])} deps={deps} /> : <RootScreen deps={deps} />
}
