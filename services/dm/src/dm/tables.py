"""Table creation: the table and its first member are stored in one transaction."""

from dataclasses import dataclass
from typing import Protocol
from uuid import UUID


class StorageError(Exception):
    """The database could not be reached or refused the write."""


class AuthError(Exception):
    """The access token is missing, invalid or expired."""


class InvalidLink(Exception):
    """No table has this join token."""


class TableClosed(Exception):
    """The table is closed to new members."""


class NotCreator(Exception):
    """The user did not create this table (or it does not exist)."""


class NotAMember(Exception):
    """The user is not a member of this table (or the table does not exist)."""


class BadRecipient(Exception):
    """A recipient is not a member of the table, or is the sender."""


@dataclass(frozen=True)
class StoredMessage:
    message_id: UUID
    table_id: UUID
    member_id: UUID
    scope: str
    body: str
    created_at: str


class NoCharacter(Exception):
    """The creator has no character, so no session can open."""


class SessionOpen(Exception):
    """A session is already open at the table."""


class SessionNotOpen(Exception):
    """The session is not open (INV-4): nothing may be committed for it."""


@dataclass(frozen=True)
class Character:
    character_id: UUID
    member_id: UUID
    table_id: UUID
    name: str
    line: str


@dataclass(frozen=True)
class OpenedSession:
    session_id: UUID
    table_id: UUID
    opened_at: str


@dataclass(frozen=True)
class PartyEntry:
    """One member of the table: the display name, and the character if they made one."""

    display_name: str
    character_name: str | None
    line: str | None


@dataclass(frozen=True)
class NpcEntry:
    name: str
    voice: str


@dataclass(frozen=True)
class DmMessage:
    """A message from the DM or one of its NPCs: no member author. The scope is never a field:
    the store always writes `table` (AD-6)."""

    body: str
    npc_name: str | None = None


@dataclass(frozen=True)
class EndedSession:
    session_id: UUID
    ended_at: str


@dataclass(frozen=True)
class Decision:
    """One admin-only log entry for a model call or a ceiling or cap stop (story 17.2)."""

    table_id: UUID
    session_id: UUID | None
    kind: str  # scene, reply or judge
    tier: str  # narrator or extractor
    model: str = ""
    input: str | None = None
    output: str | None = None
    input_tokens: int = 0
    output_tokens: int = 0
    cost_micros: int = 0
    outcome: str = "ok"  # ok, a verdict, or the cause of a stop
    error: str | None = None
    cut: bool = False
    prompt_version: str | None = None  # judge entries: hash of the judge's system prompt


@dataclass(frozen=True)
class SessionSpend:
    """The table's open session and what its model calls have cost so far, in micro-dollars."""

    session_id: UUID
    spend_micros: int


@dataclass(frozen=True)
class ReplyClaim:
    """The right to write one DM reply: the open session and the claim that finish_reply checks."""

    session_id: UUID
    claim_id: UUID


@dataclass(frozen=True)
class ReplyContext:
    """The model input for a reply, read by one database function that sees `table` scope only."""

    roster: list[dict]
    characters: list[dict]
    talk: list[dict]


class NotSpeaker(Exception):
    """The user is not the member who sent the message the question is about."""


class AlreadyAnswered(Exception):
    """The side-chat question already has an answer."""


@dataclass(frozen=True)
class Answered:
    question_id: UUID
    message_id: UUID
    relevant: bool
    answered_at: str


@dataclass(frozen=True)
class Member:
    member_id: UUID
    table_id: UUID
    user_id: str
    display_name: str
    created_at: str


@dataclass(frozen=True)
class CreatedTable:
    table_id: UUID
    member_id: UUID
    created_at: str
    join_token: UUID


@dataclass(frozen=True)
class JoinLink:
    token: UUID
    closed: bool


class TableStore(Protocol):
    def create_table(self, name: str, user_id: str) -> CreatedTable: ...

    def join_table(self, token: UUID, user_id: str, display_name: str) -> Member: ...
    def table_name_for_link(self, token: UUID) -> str: ...

    def get_join_link(self, table_id: UUID, user_id: str) -> JoinLink: ...

    def revoke_join_link(self, table_id: UUID, user_id: str) -> JoinLink: ...

    def set_table_closed(self, table_id: UUID, user_id: str, closed: bool) -> JoinLink: ...

    def post_message(self, table_id: UUID, user_id: str, body: str) -> StoredMessage: ...

    def begin_reply(self, table_id: UUID, user_id: str) -> ReplyClaim | None:
        """Claim the DM's turn. None when a reply is already being written. Raises NotAMember,
        SessionNotOpen (no open session)."""

    def is_member(self, table_id: UUID, user_id: str) -> bool: ...

    def reply_context(self, claim: ReplyClaim, table_id: UUID) -> ReplyContext:
        """The unanswered talk, recorded on the claim. Raises SessionNotOpen when the session is
        closed or the claim was lost."""

    def release_reply(self, claim: ReplyClaim) -> bool:
        """Give the claim up without a reply: clears the claim and the turn flag."""

    def finish_reply(
        self, claim: ReplyClaim, npcs: list[NpcEntry], messages: list[DmMessage], answered: bool = True
    ) -> int:
        """Store the reply and end the turn in one transaction. Raises SessionNotOpen when the
        session closed or the claim was lost."""

    def whisper(
        self, table_id: UUID, user_id: str, body: str, recipient_ids: list[UUID]
    ) -> StoredMessage: ...

    def set_message_relevance(self, message_id: UUID, relevance: str) -> bool: ...

    def post_side_chat_question(self, message_id: UUID, body: str) -> UUID | None: ...

    def member_display_name(self, member_id: UUID) -> str: ...

    def set_character(self, table_id: UUID, user_id: str, name: str, line: str) -> Character: ...

    def open_session(self, table_id: UUID, user_id: str) -> OpenedSession: ...

    def end_session(self, table_id: UUID, user_id: str) -> EndedSession:
        """Close the open session and release any reply claim. Raises NotCreator, SessionNotOpen."""

    def open_session_spend(self, table_id: UUID) -> SessionSpend | None:
        """The open session and its spend; None when no session is open."""

    def add_spend(self, session_id: UUID, micros: int) -> int | None:
        """Add to the session's spend atomically; returns the new total."""

    def record_decision(self, entry: "Decision") -> None:
        """Store one admin-only log entry. Callers treat a failure as best effort."""

    def party(self, table_id: UUID) -> list[PartyEntry]: ...

    def admin_list_tables(self) -> list[dict]:
        """Every table, read only: table_id, name, creator, member_count, open_session_id."""

    def admin_table_view(self, table_id: UUID) -> dict | None:
        """One table's DM context, read only; None for an unknown table."""

    def admin_judged_messages(self, table_id: UUID) -> list[dict] | None:
        """A table's judge entries, oldest first: text, verdict, model, prompt_version, error,
        created_at. None for an unknown table."""

    def commit_scene(
        self, session_id: UUID, npcs: list[NpcEntry], messages: list[DmMessage]
    ) -> int: ...

    def answer_side_chat_question(
        self, table_id: UUID, question_id: UUID, user_id: str, relevant: bool
    ) -> Answered: ...


@dataclass(frozen=True)
class Identity:
    user_id: str
    email: str | None
    email_confirmed: bool


class TokenVerifier(Protocol):
    def verify(self, token: str) -> str:
        """Return the token's `sub` (user id) or raise AuthError."""

    def identify(self, token: str) -> "Identity":
        """Like `verify`, but also return the account's email and whether it is confirmed."""


def build_join_link(public_base_url: str, token: UUID) -> str:
    return f"{public_base_url.rstrip('/')}/join/{token}"


class SupabaseTableStore:
    """Calls the create_game_table database function with the service role (AD-1)."""

    def __init__(self, url: str, service_role_key: str):
        from supabase import create_client

        self._client = create_client(url, service_role_key)

    def create_table(self, name: str, user_id: str) -> CreatedTable:
        try:
            res = self._client.rpc(
                "create_game_table", {"p_name": name, "p_user_id": user_id}
            ).execute()
            row = res.data[0] if isinstance(res.data, list) else res.data
            return CreatedTable(
                UUID(row["game_table_id"]),
                UUID(row["member_id"]),
                row["created_at"],
                UUID(row["join_token"]),
            )
        except Exception as exc:
            raise StorageError(type(exc).__name__) from None

    def join_table(self, token: UUID, user_id: str, display_name: str) -> Member:
        try:
            res = self._client.rpc(
                "join_game_table_by_token",
                {
                    "p_token": str(token),
                    "p_user_id": user_id,
                    "p_display_name": display_name,
                },
            ).execute()
            row = res.data[0] if isinstance(res.data, list) else res.data
            return Member(
                UUID(row["member_id"]),
                UUID(row["game_table_id"]),
                row["user_id"],
                row["display_name"],
                row["created_at"],
            )
        except Exception as exc:
            code = getattr(exc, "code", None)
            if code == "DM404":
                raise InvalidLink() from None
            if code == "DM409":
                raise TableClosed() from None
            raise StorageError(type(exc).__name__) from None

    def table_name_for_link(self, token: UUID) -> str:
        try:
            res = self._client.rpc("join_link_table_name", {"p_token": str(token)}).execute()
            name = res.data
            if isinstance(name, list):
                name = name[0] if name else None
        except Exception as exc:
            raise StorageError(type(exc).__name__) from None
        if not isinstance(name, str):
            raise InvalidLink()
        return name

    def _link_call(self, fn: str, params: dict) -> JoinLink:
        try:
            res = self._client.rpc(fn, params).execute()
            row = res.data[0] if isinstance(res.data, list) else res.data
            return JoinLink(UUID(row["token"]), bool(row["closed"]))
        except Exception as exc:
            if getattr(exc, "code", None) == "DM403":
                raise NotCreator() from None
            raise StorageError(type(exc).__name__) from None

    def get_join_link(self, table_id: UUID, user_id: str) -> JoinLink:
        return self._link_call(
            "get_join_link", {"p_table_id": str(table_id), "p_user_id": user_id}
        )

    def revoke_join_link(self, table_id: UUID, user_id: str) -> JoinLink:
        return self._link_call(
            "revoke_join_link", {"p_table_id": str(table_id), "p_user_id": user_id}
        )

    def set_table_closed(self, table_id: UUID, user_id: str, closed: bool) -> JoinLink:
        return self._link_call(
            "set_table_closed",
            {"p_table_id": str(table_id), "p_user_id": user_id, "p_closed": closed},
        )

    def post_message(self, table_id: UUID, user_id: str, body: str) -> StoredMessage:
        try:
            res = self._client.rpc(
                "post_message",
                {"p_table_id": str(table_id), "p_user_id": user_id, "p_body": body},
            ).execute()
            row = res.data[0] if isinstance(res.data, list) else res.data
            return StoredMessage(
                UUID(row["message_id"]),
                UUID(row["game_table_id"]),
                UUID(row["member_id"]),
                row["scope"],
                row["body"],
                row["created_at"],
            )
        except Exception as exc:
            if getattr(exc, "code", None) == "DM403":
                raise NotAMember() from None
            raise StorageError(type(exc).__name__) from None

    def whisper(
        self, table_id: UUID, user_id: str, body: str, recipient_ids: list[UUID]
    ) -> StoredMessage:
        try:
            res = self._client.rpc(
                "whisper",
                {
                    "p_table_id": str(table_id),
                    "p_user_id": user_id,
                    "p_body": body,
                    "p_recipient_ids": [str(r) for r in recipient_ids],
                },
            ).execute()
            row = res.data[0] if isinstance(res.data, list) else res.data
            return StoredMessage(
                UUID(row["message_id"]),
                UUID(row["game_table_id"]),
                UUID(row["member_id"]),
                row["scope"],
                row["body"],
                row["created_at"],
            )
        except Exception as exc:
            code = getattr(exc, "code", None)
            if code == "DM403":
                raise NotAMember() from None
            if code == "DM422":
                raise BadRecipient() from None
            raise StorageError(type(exc).__name__) from None

    def begin_reply(self, table_id: UUID, user_id: str) -> ReplyClaim | None:
        try:
            res = self._client.rpc(
                "begin_reply", {"p_table_id": str(table_id), "p_user_id": user_id}
            ).execute()
            rows = res.data if isinstance(res.data, list) else ([res.data] if res.data else [])
            if not rows:
                return None
            return ReplyClaim(UUID(rows[0]["session_id"]), UUID(rows[0]["claim_id"]))
        except Exception as exc:
            code = getattr(exc, "code", None)
            if code == "DM403":
                raise NotAMember() from None
            if code == "DM409":
                raise SessionNotOpen() from None
            raise StorageError(type(exc).__name__) from None

    def is_member(self, table_id: UUID, user_id: str) -> bool:
        try:
            res = self._client.rpc(
                "is_member_of", {"p_table_id": str(table_id), "p_user_id": user_id}
            ).execute()
            return bool(res.data)
        except Exception as exc:
            raise StorageError(type(exc).__name__) from None

    def reply_context(self, claim: ReplyClaim, table_id: UUID) -> ReplyContext:
        try:
            res = self._client.rpc(
                "reply_context", {"p_table_id": str(table_id), "p_claim_id": str(claim.claim_id)}
            ).execute()
            data = res.data[0] if isinstance(res.data, list) else res.data
            return ReplyContext(
                list(data["roster"]), list(data["characters"]), list(data["talk"])
            )
        except Exception as exc:
            if getattr(exc, "code", None) == "DM409":
                raise SessionNotOpen() from None
            raise StorageError(type(exc).__name__) from None

    def release_reply(self, claim: ReplyClaim) -> bool:
        try:
            res = self._client.rpc(
                "release_reply",
                {"p_session_id": str(claim.session_id), "p_claim_id": str(claim.claim_id)},
            ).execute()
            return bool(res.data)
        except Exception as exc:
            raise StorageError(type(exc).__name__) from None

    def finish_reply(
        self, claim: ReplyClaim, npcs: list[NpcEntry], messages: list[DmMessage], answered: bool = True
    ) -> int:
        try:
            res = self._client.rpc(
                "finish_reply",
                {
                    "p_session_id": str(claim.session_id),
                    "p_claim_id": str(claim.claim_id),
                    "p_npcs": [{"name": n.name, "voice": n.voice} for n in npcs],
                    "p_messages": [{"npc_name": m.npc_name, "body": m.body} for m in messages],
                    "p_answered": answered,
                },
            ).execute()
            return int(res.data)
        except Exception as exc:
            if getattr(exc, "code", None) == "DM409":
                raise SessionNotOpen() from None
            raise StorageError(type(exc).__name__) from None

    def set_message_relevance(self, message_id: UUID, relevance: str) -> bool:
        try:
            res = self._client.rpc(
                "set_message_relevance",
                {"p_message_id": str(message_id), "p_relevance": relevance},
            ).execute()
            return bool(res.data)
        except Exception as exc:
            raise StorageError(type(exc).__name__) from None

    def post_side_chat_question(self, message_id: UUID, body: str) -> UUID | None:
        try:
            res = self._client.rpc(
                "post_side_chat_question", {"p_message_id": str(message_id), "p_body": body}
            ).execute()
            return UUID(res.data) if res.data else None
        except Exception as exc:
            raise StorageError(type(exc).__name__) from None

    def member_display_name(self, member_id: UUID) -> str:
        try:
            res = (
                self._client.table("member")
                .select("display_name")
                .eq("id", str(member_id))
                .execute()
            )
            return res.data[0]["display_name"] if res.data else ""
        except Exception as exc:
            raise StorageError(type(exc).__name__) from None

    def answer_side_chat_question(
        self, table_id: UUID, question_id: UUID, user_id: str, relevant: bool
    ) -> Answered:
        try:
            res = self._client.rpc(
                "answer_side_chat_question",
                {
                    "p_table_id": str(table_id),
                    "p_question_id": str(question_id),
                    "p_user_id": user_id,
                    "p_relevant": relevant,
                },
            ).execute()
            row = res.data[0] if isinstance(res.data, list) else res.data
            return Answered(
                UUID(row["question_id"]), UUID(row["message_id"]), row["answer"], row["answered_at"]
            )
        except Exception as exc:
            code = getattr(exc, "code", None)
            if code == "DM403":
                raise NotAMember() from None
            if code == "DM406":
                raise NotSpeaker() from None
            if code == "DM409":
                raise AlreadyAnswered() from None
            raise StorageError(type(exc).__name__) from None

    def set_character(self, table_id: UUID, user_id: str, name: str, line: str) -> Character:
        try:
            res = self._client.rpc(
                "set_character",
                {"p_table_id": str(table_id), "p_user_id": user_id, "p_name": name, "p_line": line},
            ).execute()
            row = res.data[0] if isinstance(res.data, list) else res.data
            return Character(
                UUID(row["character_id"]),
                UUID(row["member_id"]),
                UUID(row["game_table_id"]),
                row["name"],
                row["line"],
            )
        except Exception as exc:
            if getattr(exc, "code", None) == "DM403":
                raise NotAMember() from None
            raise StorageError(type(exc).__name__) from None

    def open_session(self, table_id: UUID, user_id: str) -> OpenedSession:
        try:
            res = self._client.rpc(
                "open_session", {"p_table_id": str(table_id), "p_user_id": user_id}
            ).execute()
            row = res.data[0] if isinstance(res.data, list) else res.data
            return OpenedSession(UUID(row["session_id"]), UUID(row["game_table_id"]), row["opened_at"])
        except Exception as exc:
            code = getattr(exc, "code", None)
            if code == "DM403":
                raise NotCreator() from None
            if code == "DM409":
                raise SessionOpen() from None
            if code == "DM422":
                raise NoCharacter() from None
            raise StorageError(type(exc).__name__) from None

    def end_session(self, table_id: UUID, user_id: str) -> EndedSession:
        try:
            res = self._client.rpc(
                "end_session", {"p_table_id": str(table_id), "p_user_id": user_id}
            ).execute()
            row = res.data[0] if isinstance(res.data, list) else res.data
            return EndedSession(UUID(row["session_id"]), row["ended_at"])
        except Exception as exc:
            code = getattr(exc, "code", None)
            if code == "DM403":
                raise NotCreator() from None
            if code == "DM409":
                raise SessionNotOpen() from None
            raise StorageError(type(exc).__name__) from None

    def open_session_spend(self, table_id: UUID) -> SessionSpend | None:
        try:
            res = self._client.rpc("open_session_spend", {"p_table_id": str(table_id)}).execute()
            rows = res.data if isinstance(res.data, list) else ([res.data] if res.data else [])
            if not rows:
                return None
            return SessionSpend(UUID(rows[0]["session_id"]), int(rows[0]["spend_micros"]))
        except Exception as exc:
            raise StorageError(type(exc).__name__) from None

    def add_spend(self, session_id: UUID, micros: int) -> int | None:
        try:
            res = self._client.rpc(
                "add_spend", {"p_session_id": str(session_id), "p_micros": int(micros)}
            ).execute()
            return None if res.data is None else int(res.data)
        except Exception as exc:
            raise StorageError(type(exc).__name__) from None

    def admin_list_tables(self) -> list[dict]:
        try:
            res = self._client.rpc("admin_list_tables", {}).execute()
            return list(res.data or [])
        except Exception as exc:
            raise StorageError(type(exc).__name__) from None

    def admin_table_view(self, table_id: UUID) -> dict | None:
        try:
            res = self._client.rpc("admin_table_view", {"p_table_id": str(table_id)}).execute()
            data = res.data[0] if isinstance(res.data, list) else res.data
            return dict(data) if data else None
        except Exception as exc:
            raise StorageError(type(exc).__name__) from None

    def admin_judged_messages(self, table_id: UUID) -> list[dict] | None:
        try:
            res = self._client.rpc("admin_judged_messages", {"p_table_id": str(table_id)}).execute()
            return None if res.data is None else list(res.data)
        except Exception as exc:
            raise StorageError(type(exc).__name__) from None

    def record_decision(self, entry: "Decision") -> None:
        try:
            self._client.rpc(
                "record_decision",
                {
                    "p_table_id": str(entry.table_id),
                    "p_session_id": str(entry.session_id) if entry.session_id else None,
                    "p_kind": entry.kind,
                    "p_tier": entry.tier,
                    "p_model": entry.model,
                    "p_input": entry.input,
                    "p_output": entry.output,
                    "p_input_tokens": entry.input_tokens,
                    "p_output_tokens": entry.output_tokens,
                    "p_cost_micros": entry.cost_micros,
                    "p_outcome": entry.outcome,
                    "p_error": entry.error,
                    "p_cut": entry.cut,
                    "p_prompt_version": entry.prompt_version,
                },
            ).execute()
        except Exception as exc:
            raise StorageError(type(exc).__name__) from None

    def party(self, table_id: UUID) -> list[PartyEntry]:
        try:
            members = (
                self._client.table("member")
                .select("id, display_name, created_at")
                .eq("game_table_id", str(table_id))
                .order("created_at")
                .execute()
                .data
            )
            chars = (
                self._client.table("character")
                .select("member_id, name, line")
                .eq("game_table_id", str(table_id))
                .execute()
                .data
            )
        except Exception as exc:
            raise StorageError(type(exc).__name__) from None
        by_member = {c["member_id"]: c for c in chars}
        out = []
        for m in members:
            c = by_member.get(m["id"])
            out.append(PartyEntry(m["display_name"], c["name"] if c else None, c["line"] if c else None))
        return out

    def commit_scene(
        self, session_id: UUID, npcs: list[NpcEntry], messages: list[DmMessage]
    ) -> int:
        try:
            res = self._client.rpc(
                "commit_scene",
                {
                    "p_session_id": str(session_id),
                    "p_npcs": [{"name": n.name, "voice": n.voice} for n in npcs],
                    "p_messages": [{"npc_name": m.npc_name, "body": m.body} for m in messages],
                },
            ).execute()
            return int(res.data)
        except Exception as exc:
            if getattr(exc, "code", None) == "DM409":
                raise SessionNotOpen() from None
            raise StorageError(type(exc).__name__) from None


class SupabaseTokenVerifier:
    """Verifies a Supabase access token by asking Supabase Auth who it belongs to."""

    def __init__(self, url: str, anon_key: str, timeout: float = 5.0):
        self._endpoint = f"{url.rstrip('/')}/auth/v1/user"
        self._anon_key = anon_key
        self._timeout = timeout

    def verify(self, token: str) -> str:
        return self.identify(token).user_id

    def identify(self, token: str) -> Identity:
        import httpx

        try:
            res = httpx.get(
                self._endpoint,
                headers={"Authorization": f"Bearer {token}", "apikey": self._anon_key},
                timeout=self._timeout,
            )
        except httpx.HTTPError:
            raise StorageError("auth_unreachable") from None
        if res.status_code in (401, 403):
            raise AuthError()
        if res.status_code != 200:
            raise StorageError("auth_unavailable")
        try:
            body = res.json()
            sub = body.get("id")
            anonymous = body.get("is_anonymous")
        except (ValueError, AttributeError):
            raise StorageError("auth_bad_reply") from None
        if not sub or anonymous is not False:
            # INV-11: only a signed-in, non-anonymous account is served. A reply without
            # the flag is refused too (fail closed).
            raise AuthError()
        email = body.get("email")
        confirmed = bool(body.get("email_confirmed_at")) and isinstance(email, str) and bool(email)
        return Identity(sub, email if isinstance(email, str) else None, confirmed)
