"""Table creation: the table and its first member are stored in one transaction."""

from dataclasses import dataclass
from typing import Protocol
from uuid import UUID


class StorageError(Exception):
    """The database could not be reached or refused the write."""


class AuthError(Exception):
    """The access token is missing, invalid or expired."""


class TableNotFound(Exception):
    """No table has this identifier."""


class NotAMember(Exception):
    """The user is not a member of this table (or the table does not exist)."""


@dataclass(frozen=True)
class StoredMessage:
    message_id: UUID
    table_id: UUID
    member_id: UUID
    scope: str
    body: str
    created_at: str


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


class TableStore(Protocol):
    def create_table(self, name: str, user_id: str) -> CreatedTable: ...

    def join_table(self, table_id: UUID, user_id: str, display_name: str) -> Member: ...

    def post_message(self, table_id: UUID, user_id: str, body: str) -> StoredMessage: ...

    def start_dm_turn(self, table_id: UUID, user_id: str) -> bool: ...


class TokenVerifier(Protocol):
    def verify(self, token: str) -> str:
        """Return the token's `sub` (user id) or raise AuthError."""


def build_join_link(public_base_url: str, table_id: UUID) -> str:
    return f"{public_base_url.rstrip('/')}/join/{table_id}"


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
                UUID(row["game_table_id"]), UUID(row["member_id"]), row["created_at"]
            )
        except Exception as exc:  # any failure leaves no partial row (single function)
            raise StorageError(type(exc).__name__) from None


    def join_table(self, table_id: UUID, user_id: str, display_name: str) -> Member:
        try:
            res = self._client.rpc(
                "join_game_table",
                {
                    "p_table_id": str(table_id),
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
            if getattr(exc, "code", None) == "DM404":
                raise TableNotFound() from None
            raise StorageError(type(exc).__name__) from None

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

    def start_dm_turn(self, table_id: UUID, user_id: str) -> bool:
        try:
            self._client.rpc(
                "start_dm_turn", {"p_table_id": str(table_id), "p_user_id": user_id}
            ).execute()
            return True
        except Exception as exc:
            if getattr(exc, "code", None) == "DM403":
                raise NotAMember() from None
            raise StorageError(type(exc).__name__) from None


class SupabaseTokenVerifier:
    """Verifies a Supabase access token by asking Supabase Auth who it belongs to."""

    def __init__(self, url: str, anon_key: str, timeout: float = 5.0):
        self._endpoint = f"{url.rstrip('/')}/auth/v1/user"
        self._anon_key = anon_key
        self._timeout = timeout

    def verify(self, token: str) -> str:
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
        sub = res.json().get("id")
        if not sub:
            raise AuthError()
        return sub
