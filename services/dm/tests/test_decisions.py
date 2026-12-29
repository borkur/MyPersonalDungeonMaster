"""Story 17.2: the decision log (E17-REQ-08..11, 13, 16), with scripted models."""

import json
import logging

from test_reply import REPLY, say, turn
from test_scene import GOOD, TID
from test_spend import PRICING, setup
from test_tables_unit import AUTH, USER

from dm.decisions import TEXT_MAX, record
from dm.llm import LlmError
from dm.scene import CAP_NOTICE, CEILING_NOTICE
from dm.spend import Limits
from dm.tables import Decision


def test_each_call_has_one_entry_with_all_fields():  # E17-REQ-08
    c, store, llm, judge_llm, sid = setup(
        (json.dumps(GOOD), json.dumps(REPLY)), judge_reply=json.dumps({"verdict": "relevant"})
    )
    opening = store.decisions[0]
    assert (opening.kind, opening.tier, opening.model, opening.outcome) == ("scene", "narrator", "fake-narrator", "ok")
    assert (opening.input_tokens, opening.output_tokens, opening.cost_micros) == (10, 5, 20_000)
    assert opening.session_id == sid and opening.table_id == TID and opening.error is None
    assert opening.input and json.loads(opening.output)["narration"] == GOOD["narration"]
    say(store, USER, "hi")
    assert turn(c).status_code == 200
    c.post(f"/tables/{TID}/messages", json={"body": "I look around"}, headers=AUTH)
    c.app.state.drain_judging()
    kinds = [(d.kind, d.tier, d.outcome) for d in store.decisions]
    assert kinds == [("scene", "narrator", "ok"), ("reply", "narrator", "ok"), ("judge", "extractor", "relevant")]
    judged = store.decisions[2]
    assert judged.model == "fake-extractor" and judged.cost_micros == 7_000 and "I look around" in judged.input
    assert json.loads(judged.output) == {"verdict": "relevant"}


def test_failed_and_invalid_calls_store_the_error_and_no_output():  # E17-REQ-09
    c, store, llm, _, _ = setup((json.dumps(GOOD), LlmError("timeout"), json.dumps(REPLY)))
    say(store, USER, "hi")
    store.decisions.clear()
    turn(c)
    first, second = store.decisions
    assert first.outcome == "error" and first.error == "LlmError:timeout" and first.output is None
    assert second.outcome == "ok"
    store.decisions.clear()
    llm._replies[:] = ["not json"]
    say(store, USER, "again")
    turn(c)
    bad = store.decisions[0]
    assert bad.outcome == "invalid_reply" and bad.error == "invalid_reply:not_json" and bad.output is None
    assert bad.input_tokens == 10


def test_stops_are_entries_without_a_call():  # E17-REQ-10
    c, store, llm, _, _ = setup((json.dumps(GOOD), "not json", json.dumps(REPLY)), Limits(call_cap=1))
    say(store, USER, "hi")
    store.decisions.clear()
    llm.calls.clear()
    turn(c)
    assert [d.outcome for d in store.decisions] == ["invalid_reply", "call_cap"]
    stop = store.decisions[-1]
    assert (stop.outcome, stop.error, stop.input, stop.output, stop.model) == ("call_cap", "call_cap", None, None, "")
    assert len(llm.calls) == 1 and store.dm_messages[0][2] == CAP_NOTICE

    c, store, llm, _, _ = setup((json.dumps(GOOD), json.dumps(REPLY)), Limits(ceiling_micros=20_000))
    say(store, USER, "hi")
    store.decisions.clear()
    turn(c)
    assert [(d.kind, d.outcome, d.input) for d in store.decisions] == [("reply", "spend_ceiling", None)]
    assert store.dm_messages[0][2] == CEILING_NOTICE


def test_judge_skipped_at_the_ceiling_is_an_entry():  # E17-REQ-10
    c, store, llm, judge_llm, _ = setup(
        (json.dumps(GOOD),), Limits(ceiling_micros=20_000), judge_reply=json.dumps({"verdict": "relevant"})
    )
    store.decisions.clear()
    c.post(f"/tables/{TID}/messages", json={"body": "hello"}, headers=AUTH)
    c.app.state.drain_judging()
    assert judge_llm.calls == []
    assert [(d.kind, d.outcome) for d in store.decisions] == [("judge", "spend_ceiling")]


def test_long_text_is_cut_and_marked():  # E17-REQ-11
    pad = "y" * 40_000
    c, store, llm, _, _ = setup((json.dumps(GOOD),))
    record(store, Decision(TID, None, "reply", "narrator", "m", "i" * 40_000, pad, outcome="ok"))
    d = store.decisions[-1]
    assert len(d.output) == TEXT_MAX == len(d.input) and d.output == pad[:TEXT_MAX] and d.cut is True
    record(store, Decision(TID, None, "reply", "narrator", "m", "short", "short", outcome="ok"))
    assert store.decisions[-1].cut is False


def test_whisper_is_in_no_entry():  # E17-REQ-13
    c, store, llm, _, _ = setup((json.dumps(GOOD), json.dumps(REPLY)))
    store.whispers.append((TID, "WHISPER-SECRET"))
    say(store, USER, "hi")
    turn(c)
    assert store.decisions
    assert "WHISPER-SECRET" not in json.dumps([d.__dict__ for d in store.decisions], default=str)


def test_failed_write_changes_nothing_and_logs_a_label(caplog):  # E17-REQ-16
    c, store, llm, _, sid = setup((json.dumps(GOOD), json.dumps(REPLY)))
    say(store, USER, "hi")
    spend_before = store.spend[sid]
    store.fail_decision = True
    with caplog.at_level(logging.ERROR, logger="dm"):
        assert turn(c).status_code == 200
    assert store.dm_messages[0][2] == REPLY["narration"]
    assert store.spend[sid] == spend_before + 20_000
    assert any(r.message == "decision_record_failed" for r in caplog.records)
    assert REPLY["narration"] not in caplog.text


def test_pricing_failure_in_the_log_still_posts_the_reply(caplog):  # E17-REQ-16
    c, store, llm, _, sid = setup((json.dumps(GOOD), json.dumps(REPLY)))
    say(store, USER, "hi")
    calls = []

    class Boom(type(PRICING)):
        def cost_micros(self, tier, usage):
            calls.append(1)
            if len(calls) % 2 == 0:  # the spend accounting call succeeds, the log's own call raises
                raise RuntimeError("boom")
            return 20_000

    from dm.scene import SceneNarrator
    claim = store.begin_reply(TID, USER)
    with caplog.at_level(logging.ERROR, logger="dm"):
        assert SceneNarrator(llm, store, Boom(narrator=PRICING.narrator)).reply(claim, TID) is True
    assert REPLY["narration"] in [m[2] for m in store.dm_messages]
    assert any(r.message == "decision_record_failed" for r in caplog.records)
