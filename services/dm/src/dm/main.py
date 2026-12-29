"""DM service HTTP entry point."""

import json
import logging
import sys
from collections.abc import Collection
from concurrent.futures import ThreadPoolExecutor, wait as wait_futures
from urllib.parse import urlsplit
from uuid import UUID
from datetime import datetime, timezone

from fastapi import BackgroundTasks, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, field_validator
from starlette.exceptions import HTTPException as StarletteHTTPException

from dm.config import Settings, prices_unset
from dm.decisions import record_call, record_stop
from dm.llm import ClaudeAdapter
from dm.relevance import RelevanceJudge, Verdict, question_text
from dm.scene import SceneNarrator
from dm.spend import Limits, Pricing
from dm.tables import (
    AlreadyAnswered,
    AuthError,
    BadRecipient,
    InvalidLink,
    NoCharacter,
    NotAMember,
    NotCreator,
    NotSpeaker,
    SessionNotOpen,
    SessionOpen,
    StorageError,
    TableClosed,
    SupabaseTableStore,
    SupabaseTokenVerifier,
    TableStore,
    TokenVerifier,
    build_join_link,
)


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        entry = {
            "time": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        extra = getattr(record, "fields", None)
        if extra:
            entry.update(extra)
        return json.dumps(entry)


def configure_logging() -> logging.Logger:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    log = logging.getLogger("dm")
    log.handlers = [handler]
    log.setLevel(logging.INFO)
    log.propagate = False
    return log


log = configure_logging()


def error_response(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status, content={"error": {"code": code, "message": message}}
    )


class CreateTableRequest(BaseModel):
    name: str

    @field_validator("name")
    @classmethod
    def _non_empty(cls, v: str) -> str:
        v = v.strip()
        if not v or len(v) > 100:
            raise ValueError("name must be 1 to 100 characters")
        return v


class JoinTableRequest(BaseModel):
    display_name: str

    @field_validator("display_name")
    @classmethod
    def _name_bounds(cls, v: str) -> str:
        v = v.strip()
        if not v or len(v) > 50:
            raise ValueError("display_name must be 1 to 50 characters")
        return v


class PostMessageRequest(BaseModel):
    body: str

    @field_validator("body")
    @classmethod
    def _body_bounds(cls, v: str) -> str:
        if not v.strip() or len(v) > 2000 or "\x00" in v:
            raise ValueError("body must be 1 to 2000 characters")
        return v  # stored exactly as sent


class CharacterRequest(BaseModel):
    name: str
    line: str

    @field_validator("name")
    @classmethod
    def _name_bounds(cls, v: str) -> str:
        v = v.strip()
        if not v or len(v) > 60 or "\x00" in v:
            raise ValueError("name must be 1 to 60 characters")
        return v

    @field_validator("line")
    @classmethod
    def _line_bounds(cls, v: str) -> str:
        v = v.strip()
        if not v or len(v) > 300 or "\x00" in v:
            raise ValueError("line must be 1 to 300 characters")
        return v


class AnswerRequest(BaseModel):
    relevant: bool


class WhisperRequest(BaseModel):
    body: str
    recipient_ids: list[str]

    @field_validator("body")
    @classmethod
    def _body_bounds(cls, v: str) -> str:
        if not v.strip() or len(v) > 2000 or "\x00" in v:
            raise ValueError("body must be 1 to 2000 characters")
        return v

    @field_validator("recipient_ids")
    @classmethod
    def _recipient_cap(cls, v: list[str]) -> list[str]:
        if len(v) > 50:
            raise ValueError("at most 50 recipients")
        return v


def bearer_token(request: Request) -> str | None:
    scheme, _, token = request.headers.get("authorization", "").partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        return None
    return token.strip()


def web_origin(base_url: str) -> str:
    """The browser Origin for a base URL: scheme://host[:port], lowercased,
    with no path and no default port, as browsers send it."""
    parts = urlsplit(base_url.strip())
    scheme = parts.scheme.lower()
    host = (parts.hostname or "").lower()
    if not scheme or not host:
        raise ValueError(f"PUBLIC_BASE_URL is not an absolute URL: {base_url!r}")
    if ":" in host:
        host = f"[{host}]"
    default = {"http": 80, "https": 443}.get(scheme)
    port = parts.port
    return f"{scheme}://{host}" + (f":{port}" if port and port != default else "")


JUDGE_WORKERS = 4
SCENE_WORKERS = 2


def create_app(
    store: TableStore | None = None,
    verifier: TokenVerifier | None = None,
    public_base_url: str | None = None,
    extra_origins: tuple[str, ...] = (),
    judge: RelevanceJudge | None = None,
    creator_allowlist: Collection[str] | None = None,
    narrator: SceneNarrator | None = None,
    pricing: Pricing | None = None,
    limits: Limits | None = None,
    admin_emails: Collection[str] | None = None,
) -> FastAPI:
    """`judge` None means shared messages are not judged and stay pending (nothing is kept).
    `narrator` None means no session can start (503). `pricing` and `limits` default to free calls
    and the default ceiling and call cap; with no `narrator` given from settings they come from them."""
    if store is None or verifier is None or public_base_url is None:
        settings = Settings.from_env()
        if creator_allowlist is None:
            creator_allowlist = settings.creator_allowlist
        if admin_emails is None:
            admin_emails = settings.admin_emails
        models = {"extractor": settings.extractor_model}
        if settings.narrator_model:
            models["narrator"] = settings.narrator_model
        adapter = ClaudeAdapter(
            settings.anthropic_api_key,
            models,
            tier_max_tokens={"narrator": 4096},
            tier_timeouts={"narrator": 90.0},
        )
        pricing = pricing or settings.pricing
        limits = limits or settings.limits
        if prices_unset():
            log.warning(
                "model_prices_unset",
                extra={"fields": {"effect": "cost counts as zero, so only the turn call cap limits spend"}},
            )
        judge = judge or RelevanceJudge(adapter)
        store = store or SupabaseTableStore(
            settings.supabase_url, settings.supabase_service_role_key
        )
        if narrator is None and settings.narrator_model:
            narrator = SceneNarrator(adapter, store, pricing, limits)
        if narrator is None:
            log.warning("narrator_model_unset", extra={"fields": {"effect": "sessions cannot start"}})
        verifier = verifier or SupabaseTokenVerifier(
            settings.supabase_url, settings.supabase_anon_key
        )
        public_base_url = public_base_url or settings.public_base_url
        extra_origins = extra_origins or settings.cors_origins

    pricing = pricing or Pricing()
    limits = limits or Limits()

    # Unset means no one may create a table (fail closed). Compared ignoring case.
    allowlist = creator_allowlist if creator_allowlist is not None else ()

    def may_create(identity) -> bool:
        if not identity.email_confirmed or not identity.email:
            return False
        email = identity.email.strip().lower()
        return any(email == listed.strip().lower() for listed in allowlist)

    # Unset means nobody is an admin (fail closed). Compared ignoring case.
    admins = admin_emails if admin_emails is not None else ()

    def is_admin(identity) -> bool:
        if not identity.email_confirmed or not identity.email:
            return False
        email = identity.email.strip().lower()
        return any(email == listed.strip().lower() for listed in admins)

    def admin_only(request: Request, act):
        """Run a read-only admin action for a confirmed email on the admin list."""
        token = bearer_token(request)
        if token is None:
            return error_response(401, "unauthorized", "A bearer access token is required.")
        try:
            identity = verifier.identify(token)
            if not is_admin(identity):
                return error_response(403, "forbidden", "This is for the site owner.")
            return act()
        except AuthError:
            return error_response(401, "unauthorized", "The access token is not valid.")
        except StorageError as exc:
            log.error("storage_failure", extra={"fields": {"error": str(exc)}})
            return error_response(503, "storage_unavailable", "Storage is unavailable. Try again later.")

    app = FastAPI(title="DM service")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(
            dict.fromkeys([web_origin(public_base_url), *map(web_origin, extra_origins)])
        ),
        allow_methods=["POST", "GET", "PUT"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.exception_handler(RequestValidationError)
    async def _validation(_: Request, exc: RequestValidationError):
        return error_response(422, "invalid_request", "The request body is not valid.")

    @app.exception_handler(StarletteHTTPException)
    async def _http(_: Request, exc: StarletteHTTPException):
        return error_response(exc.status_code, "http_error", "The request failed.")

    @app.exception_handler(Exception)
    async def _unhandled(_: Request, exc: Exception):
        log.error("unhandled_error", extra={"fields": {"error": type(exc).__name__}})
        return error_response(500, "internal_error", "Something went wrong.")

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.post("/tables", status_code=201)
    def create_table(body: CreateTableRequest, request: Request):
        token = bearer_token(request)
        if token is None:
            return error_response(401, "unauthorized", "A bearer access token is required.")
        try:
            identity = verifier.identify(token)
            if not may_create(identity):
                return error_response(403, "forbidden", "Creating a table is by invitation.")
            created = store.create_table(body.name, identity.user_id)
        except AuthError:
            return error_response(401, "unauthorized", "The access token is not valid.")
        except StorageError as exc:
            log.error("storage_failure", extra={"fields": {"error": str(exc)}})
            return error_response(503, "storage_unavailable", "Storage is unavailable. Try again later.")
        log.info("table_created", extra={"fields": {"table_id": str(created.table_id)}})
        return {
            "table_id": str(created.table_id),
            "member_id": str(created.member_id),
            "name": body.name,
            "created_at": created.created_at,
            "join_link": build_join_link(public_base_url, created.join_token),
        }

    @app.get("/join/{link_token}")
    def join_target(link_token: str, request: Request):
        token = bearer_token(request)
        if token is None:
            return error_response(401, "unauthorized", "A bearer access token is required.")
        try:
            verifier.verify(token)
            try:
                parsed_token = UUID(link_token)
            except ValueError:
                raise InvalidLink() from None
            name = store.table_name_for_link(parsed_token)
        except AuthError:
            return error_response(401, "unauthorized", "The access token is not valid.")
        except InvalidLink:
            return error_response(404, "invalid_link", "This join link is not valid.")
        except StorageError as exc:
            log.error("storage_failure", extra={"fields": {"error": str(exc)}})
            return error_response(503, "storage_unavailable", "Storage is unavailable. Try again later.")
        return {"name": name}

    @app.post("/join/{link_token}")
    def join_table(link_token: str, body: JoinTableRequest, request: Request):
        token = bearer_token(request)
        if token is None:
            return error_response(401, "unauthorized", "A bearer access token is required.")
        try:
            user_id = verifier.verify(token)
            try:
                parsed_token = UUID(link_token)
            except ValueError:
                raise InvalidLink() from None
            member = store.join_table(parsed_token, user_id, body.display_name)
        except AuthError:
            return error_response(401, "unauthorized", "The access token is not valid.")
        except InvalidLink:
            return error_response(404, "invalid_link", "This join link is not valid.")
        except TableClosed:
            return error_response(403, "table_closed", "This table is closed to new players.")
        except StorageError as exc:
            log.error("storage_failure", extra={"fields": {"error": str(exc)}})
            return error_response(503, "storage_unavailable", "Storage is unavailable. Try again later.")
        log.info("table_joined", extra={"fields": {"table_id": str(member.table_id)}})
        return {
            "member_id": str(member.member_id),
            "table_id": str(member.table_id),
            "user_id": member.user_id,
            "display_name": member.display_name,
            "created_at": member.created_at,
        }

    def _table_action(table_id: str, request: Request, action, bad_id=NotAMember):
        token = bearer_token(request)
        if token is None:
            return error_response(401, "unauthorized", "A bearer access token is required.")
        try:
            user_id = verifier.verify(token)
            try:
                parsed_id = UUID(table_id)
            except ValueError:
                raise bad_id() from None
            return action(parsed_id, user_id)
        except AuthError:
            return error_response(401, "unauthorized", "The access token is not valid.")
        except BadRecipient:
            return error_response(422, "bad_recipient", "A recipient is not a valid member of this table.")
        except NotAMember:
            return error_response(403, "not_a_member", "You are not a member of this table.")
        except NotCreator:
            return error_response(403, "not_creator", "Only the table's creator can do this.")
        except NoCharacter:
            return error_response(422, "no_character", "Make your character before starting a session.")
        except SessionNotOpen:
            return error_response(409, "no_session", "No session is open at this table.")
        except SessionOpen:
            return error_response(409, "session_open", "A session is already open at this table.")
        except NotSpeaker:
            return error_response(403, "not_speaker", "Only the member who sent the message can answer.")
        except AlreadyAnswered:
            return error_response(409, "already_answered", "This question is already answered.")
        except StorageError as exc:
            log.error("storage_failure", extra={"fields": {"error": str(exc)}})
            return error_response(503, "storage_unavailable", "Storage is unavailable. Try again later.")

    def _creator_action(table_id: str, request: Request, action):
        return _table_action(table_id, request, action, bad_id=NotCreator)

    # Judge calls can block for the provider timeout. They run in their own small pool so a burst of
    # messages cannot occupy the threads that serve every other request.
    judge_pool = ThreadPoolExecutor(max_workers=JUDGE_WORKERS, thread_name_prefix="judge")
    judging: set = set()

    def _submit_judging(msg) -> None:
        fut = judge_pool.submit(_judge_message, msg)
        judging.add(fut)
        fut.add_done_callback(judging.discard)

    # A scene call can block for minutes, so scenes get their own two threads as well.
    scene_pool = ThreadPoolExecutor(max_workers=SCENE_WORKERS, thread_name_prefix="scene")
    app.state.scene_pool = scene_pool  # for tests

    def _submit_scene(session_id: UUID, table_id: UUID) -> None:
        fut = scene_pool.submit(narrator.open_scene, session_id, table_id)
        judging.add(fut)
        fut.add_done_callback(judging.discard)

    def _submit_reply(claim, table_id: UUID) -> None:
        try:
            fut = scene_pool.submit(narrator.reply, claim, table_id)
        except Exception as exc:  # the worker never started: give the turn back
            log.error("reply_submit_failed", extra={"fields": {"error": type(exc).__name__}})
            try:
                store.release_reply(claim)
            except Exception as rel:
                log.error("reply_release_failed", extra={"fields": {"error": type(rel).__name__}})
            return
        judging.add(fut)
        fut.add_done_callback(judging.discard)

    def _drain_judging() -> None:
        """For tests: wait until every queued judgment and scene has finished."""
        wait_futures(list(judging))

    app.state.drain_judging = _drain_judging

    def _judge_message(msg) -> None:
        """Runs after the 201. Judges once, then commits: kept, dropped, or asked (INV-6, INV-10)."""
        try:
            spend = store.open_session_spend(msg.table_id)
            if spend is not None and spend.spend_micros >= limits.ceiling_micros:
                # E03-REQ-33: no model call at the ceiling; the speaker is asked instead.
                log.info(
                    "message_judge_skipped",
                    extra={"fields": {"table_id": str(msg.table_id), "reason": "spend_ceiling"}},
                )
                try:
                    name = store.member_display_name(msg.member_id)
                    store.post_side_chat_question(msg.message_id, question_text(name, msg.body))
                finally:
                    record_stop(store, msg.table_id, spend.session_id, "judge", "extractor", "spend_ceiling")
                return
            j = judge.judge(msg.body)
            fields = {"table_id": str(msg.table_id), "latency_ms": j.latency_ms}
            if j.usage:
                fields.update(input_tokens=j.usage.input_tokens, output_tokens=j.usage.output_tokens)
                micros = pricing.cost_micros("extractor", j.usage)
                fields["cost_micros"] = micros
                if spend is not None and micros:
                    try:
                        store.add_spend(spend.session_id, micros)
                    except Exception as exc:
                        log.error("judge_spend_failed", extra={"fields": {"error": type(exc).__name__}})
            if j.error:
                fields["error"] = j.error
            log.info("message_judged", extra={"fields": {**fields, "verdict": j.verdict.value}})
            try:
                if j.verdict is Verdict.RELEVANT:
                    store.set_message_relevance(msg.message_id, "kept")
                elif j.verdict is Verdict.NOT_RELEVANT:
                    store.set_message_relevance(msg.message_id, "dropped")
                else:
                    name = store.member_display_name(msg.member_id)
                    store.post_side_chat_question(msg.message_id, question_text(name, msg.body))
            finally:
                record_call(
                    store, pricing, msg.table_id, spend.session_id if spend else None, "judge", "extractor",
                    j.model, j.input, j.output, j.usage, j.verdict.value, j.error, j.prompt_version,
                )
        except Exception as exc:
            # The message stays pending, which keeps nothing as table talk.
            log.error("judge_commit_failed", extra={"fields": {"error": type(exc).__name__}})

    @app.post("/tables/{table_id}/messages", status_code=201)
    def post_message(
        table_id: str, body: PostMessageRequest, request: Request, background: BackgroundTasks
    ):
        def act(parsed_id: UUID, user_id: str):
            msg = store.post_message(parsed_id, user_id, body.body)
            if judge is not None:
                background.add_task(_submit_judging, msg)
            log.info(
                "message_posted",
                extra={"fields": {"table_id": str(msg.table_id), "scope": msg.scope}},
            )
            return JSONResponse(
                status_code=201,
                content={
                    "message_id": str(msg.message_id),
                    "table_id": str(msg.table_id),
                    "member_id": str(msg.member_id),
                    "scope": msg.scope,
                    "body": msg.body,
                    "created_at": msg.created_at,
                },
            )

        return _table_action(table_id, request, act)

    @app.post("/tables/{table_id}/whispers", status_code=201)
    def post_whisper(table_id: str, body: WhisperRequest, request: Request):
        def act(parsed_id: UUID, user_id: str):
            try:
                recipients = [UUID(r) for r in body.recipient_ids]
            except ValueError:
                raise BadRecipient() from None
            msg = store.whisper(parsed_id, user_id, body.body, recipients)
            log.info(
                "whisper_posted",
                extra={"fields": {"table_id": str(msg.table_id), "scope": msg.scope}},
            )
            return JSONResponse(
                status_code=201,
                content={"message_id": str(msg.message_id), "scope": msg.scope},
            )

        return _table_action(table_id, request, act)

    @app.post("/tables/{table_id}/side-chat/{question_id}/answer")
    def answer_question(table_id: str, question_id: str, body: AnswerRequest, request: Request):
        def act(parsed_id: UUID, user_id: str):
            try:
                parsed_question = UUID(question_id)
            except ValueError:
                raise NotAMember() from None
            done = store.answer_side_chat_question(parsed_id, parsed_question, user_id, body.relevant)
            log.info(
                "side_chat_answered",
                extra={"fields": {"table_id": str(parsed_id), "relevant": done.relevant}},
            )
            return {
                "question_id": str(done.question_id),
                "relevant": done.relevant,
                "answered_at": done.answered_at,
            }

        return _table_action(table_id, request, act)

    @app.put("/tables/{table_id}/character")
    def put_character(table_id: str, body: CharacterRequest, request: Request):
        def act(parsed_id: UUID, user_id: str):
            c = store.set_character(parsed_id, user_id, body.name, body.line)
            log.info("character_set", extra={"fields": {"table_id": str(parsed_id)}})
            return {
                "character_id": str(c.character_id),
                "member_id": str(c.member_id),
                "name": c.name,
                "line": c.line,
            }

        return _table_action(table_id, request, act)

    @app.post("/tables/{table_id}/session", status_code=201)
    def start_session(table_id: str, request: Request, background: BackgroundTasks):
        def act(parsed_id: UUID, user_id: str):
            if narrator is None:
                return error_response(
                    503, "narrator_unavailable", "The DM has no narrator model configured, so a session cannot start."
                )
            opened = store.open_session(parsed_id, user_id)
            background.add_task(_submit_scene, opened.session_id, parsed_id)
            log.info("session_opened", extra={"fields": {"table_id": str(parsed_id)}})
            return JSONResponse(
                status_code=201,
                content={
                    "session_id": str(opened.session_id),
                    "table_id": str(opened.table_id),
                    "opened_at": opened.opened_at,
                },
            )

        return _creator_action(table_id, request, act)

    @app.post("/tables/{table_id}/session/end")
    def end_session(table_id: str, request: Request):
        def act(parsed_id: UUID, user_id: str):
            ended = store.end_session(parsed_id, user_id)
            log.info("session_ended", extra={"fields": {"table_id": str(parsed_id)}})
            return {
                "session_id": str(ended.session_id),
                "table_id": str(parsed_id),
                "ended_at": ended.ended_at,
            }

        return _creator_action(table_id, request, act)

    @app.post("/tables/{table_id}/dm-turn")
    def start_dm_turn(table_id: str, request: Request, background: BackgroundTasks):
        def act(parsed_id: UUID, user_id: str):
            if not store.is_member(parsed_id, user_id):
                raise NotAMember()
            if narrator is None:
                return error_response(
                    503, "narrator_unavailable", "The DM has no narrator model configured."
                )
            claim = store.begin_reply(parsed_id, user_id)
            if claim is None:  # a reply is already being written: this start is ignored
                log.info("dm_turn_ignored", extra={"fields": {"table_id": str(parsed_id)}})
            else:
                background.add_task(_submit_reply, claim, parsed_id)
                log.info("dm_turn_started", extra={"fields": {"table_id": str(parsed_id)}})
            return {"dm_turn_started": True}

        return _table_action(table_id, request, act)

    def _link_body(link) -> dict:
        return {
            "join_link": build_join_link(public_base_url, link.token),
            "closed": link.closed,
        }

    @app.post("/tables/{table_id}/join-link")
    def get_join_link(table_id: str, request: Request):
        def act(parsed_id: UUID, user_id: str):
            return _link_body(store.get_join_link(parsed_id, user_id))

        return _creator_action(table_id, request, act)

    @app.post("/tables/{table_id}/join-link/revoke")
    def revoke_join_link(table_id: str, request: Request):
        def act(parsed_id: UUID, user_id: str):
            link = store.revoke_join_link(parsed_id, user_id)
            log.info("join_link_revoked", extra={"fields": {"table_id": str(parsed_id)}})
            return _link_body(link)

        return _creator_action(table_id, request, act)

    @app.post("/tables/{table_id}/close")
    def close_table(table_id: str, request: Request):
        def act(parsed_id: UUID, user_id: str):
            link = store.set_table_closed(parsed_id, user_id, True)
            log.info("table_closed", extra={"fields": {"table_id": str(parsed_id)}})
            return _link_body(link)

        return _creator_action(table_id, request, act)

    @app.post("/tables/{table_id}/open")
    def open_table(table_id: str, request: Request):
        def act(parsed_id: UUID, user_id: str):
            link = store.set_table_closed(parsed_id, user_id, False)
            log.info("table_opened", extra={"fields": {"table_id": str(parsed_id)}})
            return _link_body(link)

        return _creator_action(table_id, request, act)

    @app.get("/admin/tables")
    def admin_tables(request: Request):
        return admin_only(request, lambda: {"tables": store.admin_list_tables()})

    @app.get("/admin/tables/{table_id}")
    def admin_table(table_id: str, request: Request):
        def act():
            try:
                parsed = UUID(table_id)
            except ValueError:
                return error_response(404, "not_found", "No such table.")
            view = store.admin_table_view(parsed)
            if view is None:
                return error_response(404, "not_found", "No such table.")
            return {**view, "ceiling_micros": limits.ceiling_micros}

        return admin_only(request, act)

    @app.get("/admin/tables/{table_id}/judged")
    def admin_judged(table_id: str, request: Request):
        def act():
            try:
                parsed = UUID(table_id)
            except ValueError:
                return error_response(404, "not_found", "No such table.")
            rows = store.admin_judged_messages(parsed)
            if rows is None:
                return error_response(404, "not_found", "No such table.")
            return {"messages": rows}

        return admin_only(request, act)

    return app


def app_factory() -> FastAPI:
    return create_app()
