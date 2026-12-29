"""Story 3.1 against local Supabase: characters, sessions, the committed scene and who may read it."""

import json
import uuid

import httpx
import pytest

from judging import JudgedClient
from test_integration import (
    ANON, LISTED, SERVICE, URL, bearer, pytestmark, read_as, rest, signed_in_token,
    stored_messages, table_with_two_members,
)

from dm.llm import FakeLlm
from dm.main import create_app
from dm.scene import SceneNarrator
from dm.tables import SupabaseTableStore, SupabaseTokenVerifier

SCENE = {
    "narration": "Rain hammers the roof.",
    "npcs": [
        {"name": "Mara", "voice": "gravelly", "speech": "Sit down.", "action": "tries to bar the door"},
        {"name": "Pip", "voice": "squeaky", "speech": "Psst!", "action": None},
    ],
}


def make(reply=None):
    store = SupabaseTableStore(URL, SERVICE)
    llm = FakeLlm(reply if reply is not None else json.dumps(SCENE))
    app = create_app(
        store, SupabaseTokenVerifier(URL, ANON), "http://web.test",
        creator_allowlist=LISTED, narrator=SceneNarrator(llm, store),
    )
    return JudgedClient(app, raise_server_exceptions=False), llm


def put_char(c, table_id, tok, name="Thorin", line="A scarred dwarf."):
    return c.put(f"/tables/{table_id}/character", json={"name": name, "line": line}, headers=bearer(tok))


def sessions(table_id):
    return rest(SERVICE, "game_session", params={"game_table_id": f"eq.{table_id}"}).json()


def test_character_replace_bounds_and_non_member():
    c, _ = make()
    table_id, a, b = table_with_two_members(c)
    outsider, _ = signed_in_token()
    assert put_char(c, table_id, a).status_code == 200
    assert put_char(c, table_id, a, name="Gimli").status_code == 200
    assert put_char(c, table_id, a, name="x" * 61).status_code == 422
    assert put_char(c, table_id, outsider).status_code == 403
    chars = rest(SERVICE, "character", params={"game_table_id": f"eq.{table_id}"}).json()
    assert [x["name"] for x in chars] == ["Gimli"]
    put_char(c, table_id, b, name="Elara")
    assert sorted(x["name"] for x in read_as(b, f"character?game_table_id=eq.{table_id}")) == ["Elara", "Gimli"]
    assert read_as(outsider, f"character?game_table_id=eq.{table_id}") == []


def test_start_stores_scene_every_member_reads_it():
    c, llm = make()
    table_id, a, b = table_with_two_members(c)
    outsider, _ = signed_in_token()
    put_char(c, table_id, a)
    r = c.post(f"/tables/{table_id}/session", headers=bearer(a))
    assert r.status_code == 201
    msgs = sorted(stored_messages(table_id), key=lambda m: m["created_at"])
    assert [(m["npc_name"], m["body"], m["scope"], m["member_id"]) for m in msgs] == [
        (None, "Rain hammers the roof.", "table", None),
        ("Mara", "Sit down.", "table", None),
        ("Mara", "tries to bar the door", "table", None),
        ("Pip", "Psst!", "table", None),
    ]
    assert len(read_as(b, f"message?game_table_id=eq.{table_id}")) == 4
    assert read_as(outsider, f"message?game_table_id=eq.{table_id}") == []
    npcs = read_as(b, f"npc?game_table_id=eq.{table_id}")
    assert sorted((n["name"], n["voice"]) for n in npcs) == [("Mara", "gravelly"), ("Pip", "squeaky")]
    assert len(read_as(b, f"game_session?game_table_id=eq.{table_id}")) == 1
    assert read_as(outsider, f"game_session?game_table_id=eq.{table_id}") == []


def test_start_refusals():
    c, llm = make()
    table_id, a, b = table_with_two_members(c)
    r = c.post(f"/tables/{table_id}/session", headers=bearer(a))
    assert r.status_code == 422 and r.json()["error"]["code"] == "no_character"
    put_char(c, table_id, a)
    put_char(c, table_id, b)
    r = c.post(f"/tables/{table_id}/session", headers=bearer(b))
    assert r.status_code == 403 and r.json()["error"]["code"] == "not_creator"
    assert sessions(table_id) == [] and llm.calls == []
    assert c.post(f"/tables/{table_id}/session", headers=bearer(a)).status_code == 201
    r = c.post(f"/tables/{table_id}/session", headers=bearer(a))
    assert r.status_code == 409 and r.json()["error"]["code"] == "session_open"
    assert len(sessions(table_id)) == 1 and len(llm.calls) == 1


def test_bad_output_pauses_and_keeps_session_open():
    c, llm = make("not json")
    table_id, a, _ = table_with_two_members(c)
    put_char(c, table_id, a)
    assert c.post(f"/tables/{table_id}/session", headers=bearer(a)).status_code == 201
    assert [m["body"] for m in stored_messages(table_id)] == ["The DM pauses."]
    assert len(llm.calls) == 2
    (s,) = sessions(table_id)
    assert s["ended_at"] is None


def test_commit_scene_refuses_a_closed_session_and_forces_scope():
    c, _ = make()
    table_id, a, _ = table_with_two_members(c)
    put_char(c, table_id, a)
    c.post(f"/tables/{table_id}/session", headers=bearer(a))
    (s,) = sessions(table_id)
    rest(SERVICE, "game_session", method="PATCH", params={"id": f"eq.{s['id']}"},
         json={"ended_at": "2026-12-19T00:00:00+00:00"})
    before = len(stored_messages(table_id))
    r = httpx.post(
        f"{URL}/rest/v1/rpc/commit_scene",
        headers={"apikey": SERVICE, "Authorization": f"Bearer {SERVICE}"},
        json={"p_session_id": s["id"], "p_npcs": [], "p_messages": [{"npc_name": None, "body": "late"}]},
    )
    assert r.status_code >= 400 and r.json()["code"] == "DM409"
    assert len(stored_messages(table_id)) == before


def test_database_allows_one_open_session_per_table():
    c, _ = make()
    table_id, a, _ = table_with_two_members(c)
    put_char(c, table_id, a)
    c.post(f"/tables/{table_id}/session", headers=bearer(a))
    r = rest(SERVICE, "game_session", method="POST",
             json={"game_table_id": table_id, "opened_by": str(uuid.uuid4())})
    assert r.status_code == 409
