"""Story 17.1 against local Supabase: the site owner's read-only view."""

import json
import uuid

import httpx

from judging import JudgedClient
from test_integration import (
    ANON, LISTED, SERVICE, URL, admin_user, bearer, pytestmark, signed_in_token, table_with_two_members,
)
from test_reply_integration import say
from test_scene_integration import SCENE, put_char

from dm.llm import FakeLlm
from dm.main import create_app
from dm.scene import SceneNarrator
from dm.tables import SupabaseTableStore, SupabaseTokenVerifier

ADMINS: set[str] = set()


def sign_in(email, password):
    r = httpx.post(f"{URL}/auth/v1/token?grant_type=password", headers={"apikey": ANON},
                   json={"email": email, "password": password})
    r.raise_for_status()
    return r.json()["access_token"]


def admin_token():
    _, email, password = admin_user()
    ADMINS.add(email.upper())  # case-insensitive
    return sign_in(email, password)


def make():
    store = SupabaseTableStore(URL, SERVICE)
    app = create_app(
        store, SupabaseTokenVerifier(URL, ANON), "http://web.test", creator_allowlist=LISTED,
        admin_emails=ADMINS, narrator=SceneNarrator(FakeLlm(json.dumps(SCENE)), store),
    )
    return JudgedClient(app, raise_server_exceptions=False), store


def test_admin_sees_context_and_never_whispers_or_side_chat():  # E17-REQ-03..05
    c, store = make()
    table_id, a, b = table_with_two_members(c)
    put_char(c, table_id, a)
    assert c.post(f"/tables/{table_id}/session", headers=bearer(a)).status_code == 201
    admin = admin_token()
    secret = "SECRET-" + uuid.uuid4().hex
    members = httpx.get(f"{URL}/rest/v1/member", params={"game_table_id": f"eq.{table_id}"},
                        headers={"apikey": SERVICE, "Authorization": f"Bearer {SERVICE}"}).json()
    ayla = next(m["id"] for m in members if m["display_name"] == "Ayla")
    assert c.post(f"/tables/{table_id}/whispers", json={"body": secret, "recipient_ids": [ayla]},
                  headers=bearer(a)).status_code == 201
    say(c, table_id, a, "KEPT-TALK", "kept")
    say(c, table_id, a, "DROPPED-TALK", "dropped")
    asked = say(c, table_id, b, secret + "-question", "pending")
    store.post_side_chat_question(uuid.UUID(asked), secret + "-side")

    r = c.get("/admin/tables", headers=bearer(admin))
    assert r.status_code == 200
    mine = next(t for t in r.json()["tables"] if t["table_id"] == table_id)
    assert mine["member_count"] == 2 and mine["open_session_id"] is not None and mine["creator"] == "Host"

    r = c.get(f"/admin/tables/{table_id}", headers=bearer(admin))
    assert r.status_code == 200
    body = r.json()
    assert [t["text"] for t in body["talk"]] == ["KEPT-TALK"]
    assert body["session"]["open"] is True and body["ceiling_micros"] > 0
    assert len(body["characters"]) == 2
    assert secret not in r.text
    # Reading changes nothing: the talk is still unanswered and no claim was taken.
    again = c.get(f"/admin/tables/{table_id}", headers=bearer(admin)).json()
    assert [t["text"] for t in again["talk"]] == ["KEPT-TALK"]
    sess = httpx.get(f"{URL}/rest/v1/game_session", params={"game_table_id": f"eq.{table_id}"},
                     headers={"apikey": SERVICE, "Authorization": f"Bearer {SERVICE}"}).json()
    assert sess[0]["reply_claim"] is None and sess[0]["reply_message_ids"] is None

    assert c.get(f"/admin/tables/{uuid.uuid4()}", headers=bearer(admin)).status_code == 404


def test_non_admin_gets_nothing():  # E17-REQ-02
    c, _ = make()
    table_id, a, b = table_with_two_members(c)
    admin_token()
    for tok in (a, b):
        r = c.get("/admin/tables", headers=bearer(tok))
        assert r.status_code == 403 and "tables" not in r.json()
        assert c.get(f"/admin/tables/{table_id}", headers=bearer(tok)).status_code == 403
    assert c.get("/admin/tables").status_code == 401


def test_admin_functions_are_closed_to_members_and_anon():
    c, _ = make()
    table_id, a, _ = table_with_two_members(c)
    for fn, body in (("admin_list_tables", {}), ("admin_table_view", {"p_table_id": table_id})):
        ok = httpx.post(f"{URL}/rest/v1/rpc/{fn}", headers={"apikey": SERVICE, "Authorization": f"Bearer {SERVICE}"}, json=body)
        assert ok.status_code == 200, "the function must exist for the service role"
        for key in (ANON, a):
            r = httpx.post(f"{URL}/rest/v1/rpc/{fn}", headers={"apikey": ANON, "Authorization": f"Bearer {key}"}, json=body)
            assert r.status_code in (401, 403, 404)
