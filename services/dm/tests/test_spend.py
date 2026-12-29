"""Story 3.3: ending a session and capping spend (E03-REQ-11..14, 32..35), with scripted models."""

import json
import logging
import uuid
from decimal import Decimal

from judging import JudgedClient
from test_reply import REPLY, say, turn
from test_scene import GOOD, TID, character, start
from test_tables_unit import AUTH, OTHER, USER, FakeStore, OtherVerifier

from dm.llm import FakeLlm, Usage
from dm.main import create_app
from dm.relevance import RelevanceJudge
from dm.scene import CAP_NOTICE, CEILING_NOTICE, PAUSE_NOTICE, SceneNarrator
from dm.spend import Limits, Pricing

OAUTH = {"Authorization": "Bearer other"}
# FakeLlm reports 10 input and 5 output tokens: at these prices a narrator call costs 20,000 micros
# and a judge call 7,000 micros.
PRICING = Pricing(narrator=(Decimal(1000), Decimal(2000)), extractor=(Decimal(500), Decimal(400)))


def setup(replies, limits=Limits(), judge_reply=None):
    store = FakeStore()
    store.add_table(TID, creator=USER)
    store.members[(TID, USER)] = uuid.uuid4()
    store.members[(TID, OTHER)] = uuid.uuid4()
    llm = FakeLlm(*replies)
    judge_llm = FakeLlm(judge_reply) if judge_reply else None
    app = create_app(
        store, OtherVerifier(), "https://dm.example/", creator_allowlist=("gm@example.test",),
        narrator=SceneNarrator(llm, store, PRICING, limits),
        judge=RelevanceJudge(judge_llm) if judge_llm else None, pricing=PRICING, limits=limits,
    )
    c = JudgedClient(app, raise_server_exceptions=False)
    character(c)
    assert start(c).status_code == 201
    sid = next(iter(store.sessions))
    store.dm_messages.clear()
    llm.calls.clear()
    return c, store, llm, judge_llm, sid


def end(c, headers=AUTH):
    return c.post(f"/tables/{TID}/session/end", headers=headers)


def test_cost_is_tokens_times_price_rounded_up():  # E03-REQ-32
    p = Pricing(narrator=(Decimal("3"), Decimal("15")))
    assert p.cost_micros("narrator", Usage(1_000_000, 0)) == 3_000_000
    assert p.cost_micros("narrator", Usage(1, 1)) == 18
    assert Pricing(narrator=(Decimal("0.3"), Decimal(0))).cost_micros("narrator", Usage(1, 0)) == 1
    assert p.cost_micros("narrator", None) == 0 and Pricing().cost_micros("narrator", Usage(9, 9)) == 0


def test_spend_equals_a_turn_and_a_judgment():  # E03-REQ-32
    c, store, llm, _, sid = setup((json.dumps(GOOD), json.dumps(REPLY)), judge_reply=json.dumps({"verdict": "relevant"}))
    assert store.spend[sid] == 20_000  # the opening scene
    r = c.post(f"/tables/{TID}/messages", json={"body": "I look around"}, headers=AUTH)
    assert r.status_code == 201
    assert store.spend[sid] == 27_000
    assert turn(c).status_code == 200
    assert store.spend[sid] == 47_000


def test_end_closes_the_session_and_the_turn_is_frozen():  # E03-REQ-11, 14
    c, store, llm, _, sid = setup((json.dumps(GOOD), json.dumps(REPLY)))
    say(store, USER, "hi")
    assert end(c).status_code == 200
    assert store.sessions[sid]["open"] is False
    r = turn(c)
    assert r.status_code == 409 and r.json()["error"]["code"] == "no_session"
    assert llm.calls == [] and store.dm_messages == []
    assert end(c).status_code == 409


def test_end_by_a_member_changes_nothing():  # E03-REQ-12
    c, store, llm, _, sid = setup((json.dumps(GOOD),))
    r = end(c, OAUTH)
    assert r.status_code == 403 and r.json()["error"]["code"] == "not_creator"
    assert store.sessions[sid]["open"] is True
    assert c.post(f"/tables/{TID}/session/end").status_code == 401


def test_end_releases_a_claim_in_flight_and_nothing_commits():  # E03-REQ-14
    c, store, llm, _, sid = setup((json.dumps(GOOD), json.dumps(REPLY)))
    say(store, USER, "hi")
    claim = store.begin_reply(TID, USER)
    assert end(c).status_code == 200
    assert store.claims == {} and TID not in store.turn_started
    assert SceneNarrator(llm, store, PRICING).reply(claim, TID) is False
    assert store.dm_messages == [] and llm.calls == []


def test_session_ending_during_the_call_stores_nothing():  # E03-REQ-14
    c, store, llm, _, sid = setup((json.dumps(GOOD), json.dumps(REPLY)))
    say(store, USER, "hi")
    claim = store.begin_reply(TID, USER)
    real = llm.complete

    def ending(*a):
        out = real(*a)
        store.end_session(TID, USER)
        return out

    llm.complete = ending
    assert SceneNarrator(llm, store, PRICING).reply(claim, TID) is False
    assert store.dm_messages == [] and len(llm.calls) == 1


def test_ceiling_stops_the_turn_with_a_notice_and_no_call():  # E03-REQ-33
    c, store, llm, _, sid = setup((json.dumps(GOOD), json.dumps(REPLY)), Limits(ceiling_micros=20_000))
    msg = say(store, USER, "hi")
    assert store.spend[sid] == 20_000
    assert turn(c).status_code == 200
    assert llm.calls == []
    assert [m[2] for m in store.dm_messages] == [CEILING_NOTICE]
    assert store.dm_messages[0][1] is None and store.dm_messages[0][3] == "table"
    assert TID not in store.turn_started and store.claims == {}
    assert msg.message_id not in store.replied


def test_ceiling_notice_names_the_cause_and_differs_from_pause():
    assert "spending limit" in CEILING_NOTICE and "limit of model calls" in CAP_NOTICE
    assert len({CEILING_NOTICE, CAP_NOTICE, PAUSE_NOTICE}) == 3


def test_ceiling_skips_the_judge_and_asks_the_speaker():  # E03-REQ-33
    c, store, llm, judge_llm, sid = setup(
        (json.dumps(GOOD),), Limits(ceiling_micros=20_000), judge_reply=json.dumps({"verdict": "relevant"})
    )
    r = c.post(f"/tables/{TID}/messages", json={"body": "I look around"}, headers=AUTH)
    mid = uuid.UUID(r.json()["message_id"])
    assert judge_llm.calls == []
    assert store.relevance[mid] == "asked" and len(store.questions) == 1
    assert store.spend[sid] == 20_000


def test_judge_without_an_open_session_is_not_counted_or_blocked():
    c, store, llm, judge_llm, sid = setup(
        (json.dumps(GOOD),), Limits(ceiling_micros=30_000), judge_reply=json.dumps({"verdict": "relevant"})
    )
    assert end(c).status_code == 200
    store.spend[sid] = 30_000  # at the ceiling, but no session is open
    r = c.post(f"/tables/{TID}/messages", json={"body": "hello"}, headers=AUTH)
    assert store.relevance[uuid.UUID(r.json()["message_id"])] == "kept"
    assert len(judge_llm.calls) == 1 and store.spend[sid] == 30_000


def test_call_cap_one_turns_a_needed_retry_into_the_cap_notice():  # E03-REQ-35
    c, store, llm, _, sid = setup((json.dumps(GOOD), "not json", json.dumps(REPLY)), Limits(call_cap=1))
    say(store, USER, "hi")
    llm.calls.clear()
    assert turn(c).status_code == 200
    assert len(llm.calls) == 1
    assert [m[2] for m in store.dm_messages] == [CAP_NOTICE]
    assert TID not in store.turn_started
    assert store.spend[sid] == 40_000  # the opening scene and the one failed call, both paid for


def test_call_cap_three_keeps_the_retry_once_flow():
    c, store, llm, _, _ = setup((json.dumps(GOOD), "not json", json.dumps(REPLY)))
    say(store, USER, "hi")
    llm.calls.clear()
    turn(c)
    assert len(llm.calls) == 2 and store.dm_messages[0][2] == REPLY["narration"]


def test_two_failures_still_post_the_pause_notice():
    c, store, llm, _, _ = setup((json.dumps(GOOD), "not json"))
    say(store, USER, "hi")
    turn(c)
    assert [m[2] for m in store.dm_messages] == [PAUSE_NOTICE]


def test_failed_spend_recording_does_not_fail_the_turn():
    c, store, llm, _, _ = setup((json.dumps(GOOD), json.dumps(REPLY)))
    say(store, USER, "hi")
    store.fail_spend = True  # also breaks the ceiling check: the turn pauses, never crashes
    turn(c)
    assert [m[2] for m in store.dm_messages] == [PAUSE_NOTICE]


def test_logs_hold_costs_never_text(caplog):
    c, store, llm, _, _ = setup((json.dumps(GOOD), json.dumps(REPLY)))
    say(store, USER, "private-words-xyz")
    logging.getLogger("dm").propagate = True
    with caplog.at_level(logging.INFO, logger="dm"):
        turn(c)
    logging.getLogger("dm").propagate = False
    text = " ".join(r.getMessage() + str(getattr(r, "fields", "")) for r in caplog.records)
    assert "cost_micros" in text and "private-words-xyz" not in text and "Come in" not in text


def test_settings_read_prices_ceiling_and_cap(monkeypatch):
    from dm.config import ConfigError, Settings, prices_unset
    import pytest

    base = {
        "SUPABASE_URL": "http://x", "SUPABASE_SERVICE_ROLE_KEY": "k", "SUPABASE_ANON_KEY": "a",
        "PUBLIC_BASE_URL": "http://w", "ANTHROPIC_API_KEY": "k", "EXTRACTOR_MODEL": "m",
    }
    for k, v in base.items():
        monkeypatch.setenv(k, v)
    s = Settings.from_env()
    assert s.limits == Limits(5_000_000, 3) and s.pricing == Pricing() and prices_unset()
    monkeypatch.setenv("SESSION_SPEND_CEILING", "0.25")
    monkeypatch.setenv("TURN_CALL_CAP", "1")
    monkeypatch.setenv("NARRATOR_INPUT_PRICE", "3")
    monkeypatch.setenv("NARRATOR_OUTPUT_PRICE", "15.5")
    s = Settings.from_env()
    assert s.limits == Limits(250_000, 1) and s.pricing.narrator == (Decimal(3), Decimal("15.5"))
    monkeypatch.setenv("TURN_CALL_CAP", "x")
    with pytest.raises(ConfigError):
        Settings.from_env()
    monkeypatch.setenv("TURN_CALL_CAP", "1")
    monkeypatch.setenv("NARRATOR_INPUT_PRICE", "-1")
    with pytest.raises(ConfigError):
        Settings.from_env()


def test_a_new_session_for_the_table_is_not_charged_or_called(caplog):
    c, store, llm, _, sid = setup((json.dumps(GOOD), json.dumps(REPLY)))
    say(store, USER, "hi")
    claim = store.begin_reply(TID, USER)
    store.sessions[sid]["open"] = False  # A ended and B opened while the worker ran
    other = uuid.uuid4()
    store.sessions[other] = {"table": TID, "open": True}
    logging.getLogger("dm").propagate = True
    with caplog.at_level(logging.INFO, logger="dm"):
        assert SceneNarrator(llm, store, PRICING).reply(claim, TID) is False
    logging.getLogger("dm").propagate = False
    assert llm.calls == [] and store.dm_messages == [] and store.spend.get(other, 0) == 0
    assert "reply_session_ended" in [r.getMessage() for r in caplog.records]
    assert not [r for r in caplog.records if r.levelname == "ERROR"]
