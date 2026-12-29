"""Story 3.3 against local Supabase: ending a session and the spend counter."""

import json
import uuid
from decimal import Decimal

import httpx

from judging import JudgedClient
from test_integration import (
    ANON, LISTED, SERVICE, URL, bearer, pytestmark, rest, stored_messages, table_with_two_members, turn_flag,
)
from test_reply_integration import REPLY, claim_for, dm_bodies, say
from test_scene_integration import SCENE, put_char, sessions

from dm.llm import FakeLlm
from dm.main import create_app
from dm.relevance import RelevanceJudge
from dm.scene import CAP_NOTICE, CEILING_NOTICE, SceneNarrator
from dm.spend import Limits, Pricing
from dm.tables import SupabaseTableStore, SupabaseTokenVerifier

PRICING = Pricing(narrator=(Decimal(1000), Decimal(2000)), extractor=(Decimal(500), Decimal(400)))  # 20,000 / 7,000


def make(*replies, limits=Limits(), judge_reply=None):
    store = SupabaseTableStore(URL, SERVICE)
    llm = FakeLlm(json.dumps(SCENE), *replies)
    judge_llm = FakeLlm(judge_reply) if judge_reply else None
    app = create_app(
        store, SupabaseTokenVerifier(URL, ANON), "http://web.test", creator_allowlist=LISTED,
        narrator=SceneNarrator(llm, store, PRICING, limits),
        judge=RelevanceJudge(judge_llm) if judge_llm else None, pricing=PRICING, limits=limits,
    )
    return JudgedClient(app, raise_server_exceptions=False), llm, judge_llm, store


def opened(*replies, **kw):
    c, llm, judge_llm, store = make(*replies, **kw)
    table_id, a, b = table_with_two_members(c)
    put_char(c, table_id, a)
    assert c.post(f"/tables/{table_id}/session", headers=bearer(a)).status_code == 201
    llm.calls.clear()
    return c, llm, judge_llm, store, table_id, a, b


def end(c, table_id, tok):
    return c.post(f"/tables/{table_id}/session/end", headers=bearer(tok))


def spend(table_id):
    return sessions(table_id)[0]["spend_micros"]


def test_creator_ends_the_session_and_the_turn_is_frozen():  # E03-REQ-11, 14
    c, llm, _, _, table_id, a, b = opened(json.dumps(REPLY))
    assert end(c, table_id, b).status_code == 403
    assert sessions(table_id)[0]["ended_at"] is None
    r = end(c, table_id, a)
    assert r.status_code == 200 and sessions(table_id)[0]["ended_at"] is not None
    r = c.post(f"/tables/{table_id}/dm-turn", headers=bearer(b))
    assert r.status_code == 409 and r.json()["error"]["code"] == "no_session"
    assert llm.calls == [] and end(c, table_id, a).status_code == 409


def test_ending_mid_reply_commits_nothing_and_releases_the_turn():  # E03-REQ-14
    c, llm, _, store, table_id, a, b = opened(json.dumps(REPLY))
    say(c, table_id, a, "I open the door")
    claim = claim_for(store, table_id, a)
    assert turn_flag(table_id) is True
    before = dm_bodies(table_id)
    assert end(c, table_id, a).status_code == 200
    (s,) = sessions(table_id)
    assert s["reply_claim"] is None and turn_flag(table_id) is False
    assert SceneNarrator(llm, store, PRICING).reply(claim, uuid.UUID(table_id)) is False
    assert dm_bodies(table_id) == before and llm.calls == []


def test_spend_adds_a_turn_and_a_judgment():  # E03-REQ-32
    c, llm, judge_llm, _, table_id, a, b = opened(json.dumps(REPLY), judge_reply=json.dumps({"verdict": "relevant"}))
    assert spend(table_id) == 20_000
    say(c, table_id, a, "I look around", relevance="pending")
    assert spend(table_id) == 27_000
    assert c.post(f"/tables/{table_id}/dm-turn", headers=bearer(b)).status_code == 200
    assert spend(table_id) == 47_000


def test_ceiling_blocks_turn_and_judge():  # E03-REQ-33
    c, llm, judge_llm, _, table_id, a, b = opened(
        json.dumps(REPLY), limits=Limits(ceiling_micros=20_000), judge_reply=json.dumps({"verdict": "relevant"})
    )
    say(c, table_id, a, "I look around", relevance="pending")
    assert judge_llm.calls == []
    assert [m["relevance"] for m in stored_messages(table_id) if m["body"] == "I look around"] == ["asked"]
    assert c.post(f"/tables/{table_id}/dm-turn", headers=bearer(b)).status_code == 200
    assert llm.calls == [] and spend(table_id) == 20_000
    assert dm_bodies(table_id)[-1] == (None, CEILING_NOTICE) and turn_flag(table_id) is False


def test_call_cap_notice():  # E03-REQ-35
    c, llm, _, _, table_id, a, b = opened("not json", json.dumps(REPLY), limits=Limits(call_cap=1))
    say(c, table_id, a, "I look around")
    assert c.post(f"/tables/{table_id}/dm-turn", headers=bearer(b)).status_code == 200
    assert len(llm.calls) == 1 and dm_bodies(table_id)[-1] == (None, CAP_NOTICE)


def test_spend_functions_are_closed_to_members_and_add_atomically():
    c, _, _, store, table_id, a, _ = opened()
    for fn, body in (
        ("end_session", {"p_table_id": table_id, "p_user_id": str(uuid.uuid4())}),
        ("add_spend", {"p_session_id": str(uuid.uuid4()), "p_micros": 1}),
        ("open_session_spend", {"p_table_id": table_id}),
    ):
        r = httpx.post(f"{URL}/rest/v1/rpc/{fn}", headers={"apikey": ANON, "Authorization": f"Bearer {a}"}, json=body)
        assert r.status_code in (401, 403, 404)
    sp = store.open_session_spend(uuid.UUID(table_id))
    store.add_spend(sp.session_id, 5)
    store.add_spend(sp.session_id, 7)
    store.add_spend(sp.session_id, -100)  # ignored
    assert store.open_session_spend(uuid.UUID(table_id)).spend_micros == sp.spend_micros + 12
    store.end_session(uuid.UUID(table_id), user_of_creator(a))
    assert store.open_session_spend(uuid.UUID(table_id)) is None


def user_of_creator(tok):
    from test_reply_integration import user_of

    return user_of(tok)
