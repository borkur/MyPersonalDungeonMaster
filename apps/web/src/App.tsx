import { useEffect, useRef, useState } from 'react'
import { ApiError } from './api'
import type { AdminTable, AdminTableView } from './api'
import type { Deps } from './deps'

export function errorMessage(e: unknown): string {
  if (e instanceof ApiError && e.code === 'invalid_link') {
    return 'This join link is not valid.'
  }
  if (e instanceof ApiError && e.code === 'table_closed') {
    return 'This table is closed to new players.'
  }
  return e instanceof Error ? e.message : 'Something went wrong.'
}

export function validName(raw: string, max: number): string | null {
  const name = raw.trim()
  return name.length >= 1 && name.length <= max ? name : null
}

function TableView({ tableId, deps }: { tableId: string; deps: Deps }) {
  type Data = {
    name: string
    dmTurn: boolean
    members: { id: string; name: string; userId: string }[]
    whispers: { id: string; body: string; sender: string; recipients: string[] }[]
    link: { join_link: string; closed: boolean } | null
    messages: { id: string; body: string; sender: string; npcName: string | null; fromDm: boolean; dropped: boolean }[]
    characters: { id: string; memberId: string; name: string; line: string }[]
    sessionOpen: boolean
    sideChat: { id: string; body: string; speakerUserId: string; answer: boolean | null }[]
    createdBy: string
  }
  const [data, setData] = useState<Data | null>(null)
  const [loadError, setLoadError] = useState<string | null>(null)
  const [attempt, setAttempt] = useState(0)
  const [text, setText] = useState('')
  const [whisperText, setWhisperText] = useState('')
  const [picked, setPicked] = useState<string[]>([])
  const [me, setMe] = useState<string | null>(null)
  const [actionError, setActionError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [charName, setCharName] = useState('')
  const [charLine, setCharLine] = useState('')
  const charFilled = useRef(false)

  const latest = useRef(0)
  const reload = useRef<() => Promise<void>>(async () => {})

  useEffect(() => {
    let cancelled = false
    async function load() {
      const mine = ++latest.current
      try {
        const [info, members, messages, whispers, sideChat, userId, characters, sessionOpen] = await Promise.all([
          deps.getTable(tableId),
          deps.listMembers(tableId),
          deps.listMessages(tableId),
          deps.listWhispers(tableId),
          deps.listSideChat(tableId),
          deps.getUserId(),
          deps.listCharacters(tableId),
          deps.hasOpenSession(tableId),
        ])
        let link: { join_link: string; closed: boolean } | null = null
        if (info.created_by === userId) {
          try {
            link = await deps.getJoinLink(tableId)
          } catch {
            link = null // the table still shows; only the link controls are missing
          }
        }
        if (cancelled || mine !== latest.current) return
        setData({
          name: info.name,
          dmTurn: info.dm_turn_started,
          members,
          whispers,
          link,
          messages,
          sideChat,
          characters,
          sessionOpen,
          createdBy: info.created_by,
        })
        if (!charFilled.current) {
          charFilled.current = true
          const myMember = members.find((m) => m.userId === userId)
          const mine = characters.find((c) => c.memberId === myMember?.id)
          if (mine) {
            setCharName(mine.name)
            setCharLine(mine.line)
          }
        }
        setMe(userId)
        setLoadError(null)
      } catch (e) {
        if (!cancelled && mine === latest.current) setLoadError(errorMessage(e))
      }
    }
    reload.current = load
    const unsubscribe = deps.subscribeTable(tableId, () => void load())
    void load()
    return () => {
      cancelled = true
      unsubscribe()
    }
  }, [deps, tableId, attempt])

  async function send(e: React.FormEvent) {
    e.preventDefault()
    if (!text.trim() || [...text].length > 2000) {
      setActionError('Enter a message of 1 to 2000 characters.')
      return
    }
    setActionError(null)
    setBusy(true)
    try {
      await deps.sendMessage(tableId, text)
      setText('')
      await reload.current()
    } catch (err) {
      setActionError(errorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  async function sendWhisper(e: React.FormEvent) {
    e.preventDefault()
    if (!whisperText.trim() || [...whisperText].length > 2000) {
      setActionError('Enter a whisper of 1 to 2000 characters.')
      return
    }
    setActionError(null)
    setBusy(true)
    try {
      await deps.sendWhisper(tableId, whisperText, picked)
      setWhisperText('')
      setPicked([])
      await reload.current()
    } catch (err) {
      setActionError(errorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  async function answer(questionId: string, relevant: boolean) {
    setActionError(null)
    try {
      await deps.answerSideChat(tableId, questionId, relevant)
      await reload.current()
    } catch (err) {
      setActionError(
        err instanceof ApiError && err.code === 'already_answered'
          ? 'This question is already answered.'
          : errorMessage(err),
      )
      await reload.current()
    }
  }

  async function linkAction(act: () => Promise<{ join_link: string; closed: boolean }>) {
    setActionError(null)
    try {
      const link = await act()
      latest.current++ // drop any load that started before this change
      setData((d) => (d ? { ...d, link } : d))
    } catch (err) {
      setActionError(errorMessage(err))
    }
  }

  async function saveCharacter(e: React.FormEvent) {
    e.preventDefault()
    const name = validName(charName, 60)
    const line = validName(charLine, 300)
    if (!name || !line) {
      setActionError('Enter a character name of 1 to 60 characters and a description of 1 to 300.')
      return
    }
    setActionError(null)
    setBusy(true)
    try {
      await deps.setCharacter(tableId, name, line)
      await reload.current()
    } catch (err) {
      setActionError(errorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  async function startSession() {
    setActionError(null)
    setBusy(true)
    try {
      await deps.startSession(tableId)
      await reload.current()
    } catch (err) {
      setActionError(errorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  async function endSession() {
    setActionError(null)
    setBusy(true)
    try {
      await deps.endSession(tableId)
      await reload.current()
    } catch (err) {
      setActionError(errorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  async function dmTurn() {
    setActionError(null)
    try {
      await deps.startDmTurn(tableId)
      await reload.current()
    } catch (err) {
      setActionError(errorMessage(err))
    }
  }

  if (!data) {
    return loadError ? (
      <div>
        <p role="alert">{loadError}</p>
        <button type="button" onClick={() => setAttempt((n) => n + 1)}>
          Retry
        </button>
      </div>
    ) : (
      <p>Loading your table...</p>
    )
  }
  return (
    <div>
      <h1>{data.name}</h1>
      {data.link && (
        <section aria-label="Join link">
          <p>
            Join link: <a href={data.link.join_link}>{data.link.join_link}</a>
          </p>
          <p>{data.link.closed ? 'The table is closed to new players.' : 'The table is open to new players.'}</p>
          <button type="button" onClick={() => void linkAction(() => deps.revokeJoinLink(tableId))}>
            Revoke link
          </button>
          <button
            type="button"
            onClick={() => void linkAction(() => deps.setTableClosed(tableId, !data.link!.closed))}
          >
            {data.link.closed ? 'Open table' : 'Close table'}
          </button>
        </section>
      )}
      <ul aria-label="Members">
        {data.members.map((m) => (
          <li key={m.id}>{m.name || '(unnamed)'}</li>
        ))}
      </ul>
      <ul aria-label="Characters">
        {data.characters.map((c) => {
          const owner = data.members.find((m) => m.id === c.memberId)
          return (
            <li key={c.id}>
              <strong>{c.name}</strong> ({owner?.name || '(unnamed)'}): {c.line}
            </li>
          )
        })}
      </ul>
      <form aria-label="Character" onSubmit={saveCharacter}>
        <label>
          Character name
          <input value={charName} onChange={(e) => setCharName(e.target.value)} />
        </label>
        <label>
          Character description
          <input value={charLine} onChange={(e) => setCharLine(e.target.value)} />
        </label>
        <button type="submit" disabled={busy}>
          Save character
        </button>
      </form>
      {data.createdBy === me && !data.sessionOpen && (
        <button type="button" disabled={busy} onClick={() => void startSession()}>
          Start session
        </button>
      )}
      {data.createdBy === me && data.sessionOpen && (
        <button type="button" disabled={busy} onClick={() => void endSession()}>
          End session
        </button>
      )}
      {data.sessionOpen && <p role="status">A session is open.</p>}
      <ul aria-label="Messages">
        {data.messages.map((m) => (
          <li key={m.id}>
            {m.dropped && (
              <span role="img" aria-label="judged off-topic" title="judged off-topic">
                ⊘{' '}
              </span>
            )}
            <strong>{m.npcName ?? (m.fromDm ? 'DM' : m.sender || '(unnamed)')}</strong>{' '}
            {m.dropped ? <em>{m.body}</em> : m.body}
          </li>
        ))}
      </ul>
      <ul aria-label="Side chat">
        {data.sideChat.map((q) => (
          <li key={q.id}>
            {q.body}{' '}
            {q.answer !== null ? (
              <em>{q.answer ? 'Answered: yes, about the game.' : 'Answered: no, not about the game.'}</em>
            ) : q.speakerUserId === me ? (
              <>
                <button type="button" onClick={() => void answer(q.id, true)}>
                  Yes, about the game
                </button>
                <button type="button" onClick={() => void answer(q.id, false)}>
                  No, not about the game
                </button>
              </>
            ) : (
              <em>Waiting for the speaker.</em>
            )}
          </li>
        ))}
      </ul>
      <ul aria-label="Whispers">
        {data.whispers.map((w) => (
          <li key={w.id}>
            <strong>{w.sender || '(unnamed)'}</strong>{' '}
            {w.recipients.length ? `to ${w.recipients.map((r) => r || '(unnamed)').join(', ')}` : 'to the DM'}{' '}
            {w.body}
          </li>
        ))}
      </ul>
      {data.dmTurn && <p role="status">The DM is acting.</p>}
      {loadError && <p role="alert">{loadError}</p>}
      <form onSubmit={send}>
        <label>
          Message
          <input value={text} onChange={(e) => setText(e.target.value)} />
        </label>
        <button type="submit" disabled={busy}>
          Send
        </button>
      </form>
      <form aria-label="Whisper" onSubmit={sendWhisper}>
        <label>
          Whisper message
          <input value={whisperText} onChange={(e) => setWhisperText(e.target.value)} />
        </label>
        {data.members
          .filter((m) => m.userId !== me)
          .map((m) => (
            <label key={m.id}>
              <input
                type="checkbox"
                checked={picked.includes(m.id)}
                onChange={(e) =>
                  setPicked((p) => (e.target.checked ? [...p, m.id] : p.filter((x) => x !== m.id)))
                }
              />
              to {m.name || '(unnamed)'}
            </label>
          ))}
        <button type="submit" disabled={busy}>
          Send whisper
        </button>
      </form>
      <button type="button" onClick={dmTurn}>
        DM's turn
      </button>
      {actionError && <p role="alert">{actionError}</p>}
    </div>
  )
}

function JoinPanel({
  linkToken,
  deps,
  onJoined,
}: {
  linkToken: string
  deps: Deps
  onJoined?: () => void
}) {
  const [name, setName] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [invalid, setInvalid] = useState(false)
  const [joinedTable, setJoinedTable] = useState<string | null>(null)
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
      setJoinedTable(await deps.joinTable(linkToken, clean))
      onJoined?.()
      setInvalid(false)
    } catch (err) {
      setInvalid(err instanceof ApiError && (err.code === 'invalid_link' || err.code === 'table_closed'))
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
      {joinedTable && !invalid && <TableView tableId={joinedTable} deps={deps} />}
    </div>
  )
}

function tokenOf(joinLink: string): string {
  return joinLink.replace(/\/+$/, '').split('/').pop() ?? ''
}

function CreateScreen({ deps }: { deps: Deps }) {
  const [name, setName] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [created, setCreated] = useState<{ table_id: string; join_link: string } | null>(null)
  const [creatorJoined, setCreatorJoined] = useState(false)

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
      setCreatorJoined(false)
      setCreated(await deps.createTable(clean))
    } catch (err) {
      setCreated(null)
      setError(
        err instanceof ApiError && err.code === 'forbidden'
          ? 'Creating a table is by invitation.'
          : errorMessage(err),
      )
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
          {!creatorJoined && (
            <p>
              Share this link: <a href={created.join_link}>{created.join_link}</a>
            </p>
          )}
          <h2>Your name at the table</h2>
          <JoinPanel
            key={created.table_id}
            linkToken={tokenOf(created.join_link)}
            deps={deps}
            onJoined={() => setCreatorJoined(true)}
          />
        </section>
      )}
    </main>
  )
}

function JoinScreen({ linkToken, deps }: { linkToken: string; deps: Deps }) {
  const [error, setError] = useState<string | null>(null)
  const [tableName, setTableName] = useState<string | null>(null)
  const [badLink, setBadLink] = useState(false)
  const [looked, setLooked] = useState(false)

  useEffect(() => {
    let cancelled = false
    ;(async () => {
      try {
        const name = await deps.getJoinTarget(linkToken)
        if (!cancelled) setTableName(name)
      } catch (e) {
        if (cancelled) return
        setError(errorMessage(e))
        setBadLink(e instanceof ApiError && e.code === 'invalid_link')
      }
      if (!cancelled) setLooked(true)
    })()
    return () => {
      cancelled = true
    }
  }, [deps, linkToken])

  return (
    <main>
      <h1>Join a table</h1>
      {tableName && <h2>{tableName}</h2>}
      {error && <p role="alert">{error}</p>}
      {looked && !badLink && <JoinPanel linkToken={linkToken} deps={deps} />}
    </main>
  )
}

const dollars = (micros: number) => `$${(micros / 1_000_000).toFixed(2)}`

/** The Admin link: shown only when the admin table list loads (a 403 or any failure hides it). */
function AdminLink({ deps }: { deps: Deps }) {
  const [admin, setAdmin] = useState(false)
  useEffect(() => {
    let cancelled = false
    deps
      .listAdminTables()
      .then(() => !cancelled && setAdmin(true))
      .catch(() => {})
    return () => {
      cancelled = true
    }
  }, [deps])
  return admin ? <a href="/admin">Admin</a> : null
}

function AdminScreen({ deps }: { deps: Deps }) {
  const [tables, setTables] = useState<AdminTable[] | null>(null)
  const [view, setView] = useState<AdminTableView | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false
    deps
      .listAdminTables()
      .then((t) => !cancelled && setTables(t))
      .catch((e) => {
        if (cancelled) return
        setError(e instanceof ApiError && e.status === 403 ? 'This page is for the site owner.' : errorMessage(e))
      })
    return () => {
      cancelled = true
    }
  }, [deps])

  async function open(id: string) {
    setError(null)
    try {
      setView(await deps.getAdminTable(id))
    } catch (e) {
      setError(errorMessage(e))
    }
  }

  return (
    <main>
      <h1>Admin</h1>
      {error && <p role="alert">{error}</p>}
      {tables && (
        <ul aria-label="Tables">
          {tables.map((t) => (
            <li key={t.table_id}>
              <button type="button" onClick={() => void open(t.table_id)}>
                {t.name}
              </button>{' '}
              by {t.creator || 'unknown'}, {t.member_count} members, {t.open_session_id ? 'session open' : 'no session open'}
            </li>
          ))}
        </ul>
      )}
      {view && (
        <section aria-label="Table view">
          <h2>{view.name}</h2>
          <p>
            {view.session.open
              ? `Session open. Spend ${dollars(view.session.spend_micros ?? 0)} of ${dollars(view.ceiling_micros)}.`
              : `No session open. Ceiling ${dollars(view.ceiling_micros)}.`}
          </p>
          <h3>Characters</h3>
          <ul>
            {view.characters.map((c, i) => (
              <li key={i}>
                {c.member}: {c.name}, {c.line}
              </li>
            ))}
          </ul>
          <h3>NPC roster</h3>
          <ul>
            {view.roster.map((n) => (
              <li key={n.name}>
                {n.name}: {n.voice}
              </li>
            ))}
          </ul>
          <h3>Unanswered talk</h3>
          <ul>
            {view.talk.map((m, i) => (
              <li key={i}>
                {m.speaker}: {m.text}
              </li>
            ))}
          </ul>
          <h3>Decisions</h3>
          {(view.decisions ?? []).length === 0 && <p>No decisions yet.</p>}
          <ol aria-label="Decisions" reversed>
            {(view.decisions ?? []).map((d) => (
              <li key={d.id}>
                <p>
                  {d.kind} {d.model || d.tier}: {d.outcome}
                  {d.error && d.error !== d.outcome ? ` (${d.error})` : ''}, {d.input_tokens} in / {d.output_tokens} out,{' '}
                  ${(d.cost_micros / 1_000_000).toFixed(4)}, {new Date(d.created_at).toLocaleString()}
                  {d.cut ? ', cut' : ''}
                </p>
                {d.input !== null && (
                  <details>
                    <summary>Input</summary>
                    <pre>{d.input}</pre>
                  </details>
                )}
                {d.output !== null && (
                  <details>
                    <summary>Output</summary>
                    <pre>{d.output}</pre>
                  </details>
                )}
              </li>
            ))}
          </ol>
        </section>
      )}
    </main>
  )
}

type RootState =
  | { kind: 'loading' }
  | { kind: 'create' }
  | { kind: 'table'; id: string }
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
        if (!cancelled) setState({ kind: 'table', id: table.id })
      } catch (e) {
        if (!cancelled) setState({ kind: 'error', message: errorMessage(e) })
      }
    })()
    return () => {
      cancelled = true
    }
  }, [deps, attempt])

  if (state.kind === 'create')
    return (
      <>
        <AdminLink deps={deps} />
        <CreateScreen deps={deps} />
      </>
    )
  return (
    <main>
      <AdminLink deps={deps} />
      {state.kind === 'loading' && <p>Loading your table...</p>}
      {state.kind === 'error' && (
        <>
          <p role="alert">{state.message}</p>
          <button type="button" onClick={() => setAttempt((n) => n + 1)}>
            Retry
          </button>
        </>
      )}
      {state.kind === 'table' && <TableView tableId={state.id} deps={deps} />}
    </main>
  )
}

/** An email-link failure Supabase Auth puts in the URL hash (expired or used link), else null. */
export function linkErrorFromHash(hash: string): string | null {
  const params = new URLSearchParams(hash.replace(/^#/, ''))
  if (!params.get('error') && !params.get('error_code')) return null
  return 'This sign-in link has expired or was already used. Request a new one below.'
}

function SignInScreen({ deps, linkError }: { deps: Deps; linkError: string | null }) {
  const [email, setEmail] = useState('')
  const [sent, setSent] = useState(false)
  const [error, setError] = useState<string | null>(linkError)
  const [busy, setBusy] = useState(false)

  async function submit(e: React.FormEvent) {
    e.preventDefault()
    const address = email.trim()
    if (!address) {
      setError('Enter your email address.')
      return
    }
    setBusy(true)
    setError(null)
    try {
      await deps.requestSignInLink(address, window.location.origin + window.location.pathname)
      setSent(true)
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <main>
      <h1>Sign in</h1>
      {error && <p role="alert">{error}</p>}
      {sent && (
        <p role="status">
          Check your email: we sent a sign-in link to {email.trim()}. Open it on this device or another.
        </p>
      )}
      <form onSubmit={submit}>
        <label>
          Email
          <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} />
        </label>
        <button type="submit" disabled={busy}>
          {sent ? 'Send a new link' : 'Email me a sign-in link'}
        </button>
      </form>
    </main>
  )
}

/** Shows the sign-in screen until a session exists; renders children only when signed in. */
function SessionGate({ deps, hash, children }: { deps: Deps; hash: string; children: React.ReactNode }) {
  const [state, setState] = useState<'loading' | 'out' | 'in' | 'error'>('loading')
  const [message, setMessage] = useState('')
  const [attempt, setAttempt] = useState(0)
  const [linkError] = useState(() => linkErrorFromHash(hash))

  useEffect(() => {
    let cancelled = false
    const unsubscribe = deps.onAuthChange((signedIn) => {
      if (!cancelled) setState(signedIn ? 'in' : 'out')
    })
    setState('loading')
    deps
      .getSession()
      .then((signedIn) => {
        if (!cancelled) setState(signedIn ? 'in' : 'out')
      })
      .catch((e) => {
        if (cancelled) return
        setMessage(errorMessage(e))
        setState('error')
      })
    return () => {
      cancelled = true
      unsubscribe()
    }
  }, [deps, attempt])

  if (state === 'in') return <>{children}</>
  if (state === 'out') return <SignInScreen deps={deps} linkError={linkError} />
  return (
    <main>
      {state === 'loading' && <p>Loading...</p>}
      {state === 'error' && (
        <>
          <p role="alert">{message}</p>
          <button type="button" onClick={() => setAttempt((n) => n + 1)}>
            Retry
          </button>
        </>
      )}
    </main>
  )
}

export function App({ deps, path, hash }: { deps: Deps; path?: string; hash?: string }) {
  const current = path ?? window.location.pathname
  const match = current.match(/^\/join\/([^/]+)\/?$/)
  return (
    <SessionGate deps={deps} hash={hash ?? window.location.hash}>
      {match ? (
        <JoinScreen linkToken={decodeURIComponent(match[1])} deps={deps} />
      ) : /^\/admin\/?$/.test(current) ? (
        <AdminScreen deps={deps} />
      ) : (
        <RootScreen deps={deps} />
      )}
    </SessionGate>
  )
}
