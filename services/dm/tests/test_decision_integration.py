"""Story 17.2 against local Supabase: the decision log is service-only and shows in the admin view."""

import json
import uuid

import httpx

from judging import JudgedClient
from test_admin_integration import ADMINS, admin_token
from test_integration import (
    ANON, LISTED, SERVICE, URL, bearer, pytestmark, rest, table_with_two_members,
)
from test_reply_integration import REPLY, say
from test_scene_integration import SCENE, put_char

from dm.decisions import record
from dm.llm import FakeLlm
from dm.main import create_app
from dm.relevance import RelevanceJudge
from dm.scene import SceneNarrator
from dm.tables import Decision, SupabaseTableStore, SupabaseTokenVerifier


def make():
    store = SupabaseTableStore(URL, SERVICE)
    llm = FakeLlm(json.dumps(SCENE), json.dumps(REPLY))
    app = create_app(
        store, SupabaseTokenVerifier(URL, ANON), "http://web.test", creator_allowlist=LISTED,
        admin_emails=ADMINS, narrator=SceneNarrator(llm, store),
        judge=RelevanceJudge(FakeLlm(json.dumps({"verdict": "relevant"}))),
    )
    return JudgedClient(app, raise_server_exceptions=False), store


def log_rows(table_id):
    return rest(SERVICE, "dm_decision", params={"game_table_id": f"eq.{table_id}"}).json()


def test_log_is_newest_first_in_the_admin_view_and_closed_to_members():  # E17-REQ-08, 12, 13, 15
    c, store = make()
    table_id, a, b = table_with_two_members(c)
    put_char(c, table_id, a)
    secret = "WHISPER-" + uuid.uuid4().hex
    assert c.post(f"/tables/{table_id}/session", headers=bearer(a)).status_code == 201
    members = rest(SERVICE, "member", params={"game_table_id": f"eq.{table_id}"}).json()
    ayla = next(m["id"] for m in members if m["display_name"] == "Ayla")
    assert c.post(f"/tables/{table_id}/whispers", json={"body": secret, "recipient_ids": [ayla]},
                  headers=bearer(a)).status_code == 201
    say(c, table_id, a, "I knock", "kept")
    assert c.post(f"/tables/{table_id}/dm-turn", headers=bearer(b)).status_code in (200, 202)
    c.app.state.drain_judging()
    c.post(f"/tables/{table_id}/messages", json={"body": "judge me"}, headers=bearer(a))

    admin = admin_token()
    view = c.get(f"/admin/tables/{table_id}", headers=bearer(admin)).json()
    kinds = [d["kind"] for d in view["decisions"]]
    assert kinds == ["judge", "reply", "judge", "scene"]
    assert view["decisions"][0]["outcome"] == "relevant" and view["decisions"][3]["model"] == "fake-narrator"
    assert secret not in json.dumps(log_rows(table_id))

    for key in (ANON, a, b):  # E17-REQ-12: REST returns nothing or refuses
        r = httpx.get(f"{URL}/rest/v1/dm_decision", params={"game_table_id": f"eq.{table_id}"},
                      headers={"apikey": ANON, "Authorization": f"Bearer {key}"})
        assert r.status_code in (401, 403) or r.json() == []
    seeded = log_rows(table_id)
    row = {"game_table_id": table_id, "kind": "x", "tier": "x", "outcome": "x"}
    for key in (ANON, a, b):
        hdr = {"apikey": ANON, "Authorization": f"Bearer {key}"}
        url = f"{URL}/rest/v1/dm_decision"
        attempts = (
            httpx.post(url, headers=hdr, json=row),
            httpx.patch(url, headers=hdr, params={"game_table_id": f"eq.{table_id}"}, json={"outcome": "hacked"}),
            httpx.delete(url, headers=hdr, params={"game_table_id": f"eq.{table_id}"}),
        )
        for r in attempts:
            assert r.status_code in (200, 201, 204, 401, 403)
        assert log_rows(table_id) == seeded  # nothing inserted, changed or removed
    r = httpx.post(f"{URL}/rest/v1/rpc/record_decision", headers={"apikey": ANON, "Authorization": f"Bearer {a}"},
                   json={"p_table_id": table_id, "p_kind": "x", "p_tier": "x", "p_outcome": "x"})
    assert r.status_code in (401, 403, 404)


def test_entries_are_cut_and_deleted_with_their_table():  # E17-REQ-11, 14
    c, store = make()
    table_id, a, _ = table_with_two_members(c)
    record(store, Decision(uuid.UUID(table_id), None, "reply", "narrator", "m", "i" * 40_000, "o" * 40_000))
    (row,) = log_rows(table_id)
    assert len(row["input"]) == 30_000 == len(row["output"]) and row["cut"] is True
    rest(SERVICE, "game_table", method="DELETE", params={"id": f"eq.{table_id}"})
    assert log_rows(table_id) == []


def test_judged_export_has_text_and_version_and_refuses_members():  # E18-REQ-01..03
    c, store = make()
    table_id, a, b = table_with_two_members(c)
    tid = uuid.UUID(table_id)
    c.post(f"/tables/{table_id}/messages", json={"body": "I draw my sword"}, headers=bearer(a))
    c.app.state.drain_judging()
    record(store, Decision(tid, None, "judge", "extractor", "m", json.dumps({"message": "old prompt"}),
                           '{"verdict": "unsure"}', outcome="unsure", prompt_version="oldversion1"))
    record(store, Decision(tid, None, "reply", "narrator", "m", "not a judge entry", "x"))
    admin = admin_token()
    r = c.get(f"/admin/tables/{table_id}/judged", headers=bearer(admin))
    assert r.status_code == 200
    rows = r.json()["messages"]
    assert [(m["text"], m["verdict"]) for m in rows] == [("I draw my sword", "relevant"), ("old prompt", "unsure")]
    assert rows[0]["prompt_version"] and rows[0]["prompt_version"] != rows[1]["prompt_version"] == "oldversion1"
    assert rows[0]["model"]
    assert c.get(f"/admin/tables/{table_id}/judged", headers=bearer(a)).status_code == 403
    assert c.get(f"/admin/tables/{table_id}/judged").status_code == 401
    assert c.get(f"/admin/tables/{uuid.uuid4()}/judged", headers=bearer(admin)).status_code == 404
    for key in (ANON, a):  # the export function is service-only
        r = httpx.post(f"{URL}/rest/v1/rpc/admin_judged_messages",
                       headers={"apikey": ANON, "Authorization": f"Bearer {key}"}, json={"p_table_id": table_id})
        assert r.status_code in (401, 403, 404)
