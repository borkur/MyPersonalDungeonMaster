"""Story 18.1 (no database, no model): prompt version, scoring maths and the harness report."""

import json
import pathlib
from decimal import Decimal

import pytest

from dm import judge_eval, relevance
from dm.judge_eval import Item, format_report, parse_labelled, percentile, run, score, wilson
from dm.llm import FakeLlm, Usage
from dm.relevance import Judgment, RelevanceJudge, Verdict, prompt_version
from dm.spend import Pricing

STARTER = pathlib.Path(__file__).parent.parent / "evals" / "starter.jsonl"
V = {"g": Verdict.RELEVANT, "o": Verdict.NOT_RELEVANT, "u": Verdict.UNSURE}


class Scripted:
    """A judge that answers from a list of (verdict, latency_ms, error) or raises."""

    def __init__(self, *answers):
        self._answers = list(answers)

    def judge(self, text):
        a = self._answers.pop(0)
        if isinstance(a, Exception):
            raise a
        verdict, latency, error = (a + (None,))[:3] if len(a) == 2 else a
        usage = None if error and error != "invalid_reply" else Usage(10, 5)
        return Judgment(V[verdict], usage, latency, error)


def test_prompt_version_is_a_short_hash_that_follows_the_text():  # E18-REQ-01, 02
    assert relevance.PROMPT_VERSION == prompt_version(relevance.SYSTEM_PROMPT)
    assert len(relevance.PROMPT_VERSION) == 12
    changed = relevance.SYSTEM_PROMPT.replace("Use ", "use ", 1)
    assert changed != relevance.SYSTEM_PROMPT and prompt_version(changed) != relevance.PROMPT_VERSION
    j = RelevanceJudge(FakeLlm(json.dumps({"verdict": "relevant"}))).judge("hi")
    assert j.prompt_version == relevance.PROMPT_VERSION


def test_scoring_equals_hand_computed_values():  # E18-REQ-05
    items = [Item("a", "game"), Item("b", "game"), Item("c", "game"), Item("d", "off-topic"),
             Item("e", "off-topic"), Item("f", "off-topic"), Item("g", "unsure")]
    judge = Scripted(("g", 1), ("g", 1), ("o", 1), ("o", 1), ("g", 1), ("u", 1), ("u", 1))
    r = score(run(judge, items))
    g, o, u = r["labels"]["game"], r["labels"]["off-topic"], r["labels"]["unsure"]
    assert (g["precision"]["value"], g["recall"]["value"]) == (pytest.approx(2 / 3), pytest.approx(2 / 3))
    assert (o["precision"]["value"], o["recall"]["value"]) == (0.5, pytest.approx(1 / 3))
    assert (u["precision"]["value"], u["recall"]["value"]) == (0.5, 1.0)
    assert r["asked"]["value"] == pytest.approx(2 / 7) and r["asked"]["successes"] == 2
    assert r["failures"] == 0


def test_wilson_interval_values():
    lo, hi = wilson(2, 3)
    assert lo == pytest.approx(0.2077, abs=1e-3) and hi == pytest.approx(0.9385, abs=1e-3)
    assert wilson(0, 10)[0] == 0.0 and wilson(10, 10)[1] == pytest.approx(1.0)
    assert wilson(0, 0) is None


def test_an_empty_label_class_reports_na():  # E18-REQ-04
    r = score(run(Scripted(("g", 1), ("g", 1)), [Item("a", "game"), Item("b", "game")]))
    assert r["labels"]["off-topic"]["recall"]["value"] is None
    assert r["labels"]["off-topic"]["precision"]["value"] is None
    report = format_report(r, "m")
    assert "n/a" in report and "95 percent Wilson" in report


def test_failed_calls_count_unsure_and_are_reported():  # E18-REQ-07
    items = [Item("a", "game"), Item("b", "game"), Item("c", "off-topic"), Item("d", "unsure")]
    judge = Scripted(RuntimeError("down"), ("u", 5, "LlmError:timeout"), ("o", 5), ("u", 5, "invalid_reply"))
    r = score(run(judge, items))
    assert r["failures"] == 2 and r["invalid_replies"] == 1
    assert r["asked"]["successes"] == 3  # the two failures and the invalid reply all count unsure
    assert r["labels"]["unsure"]["recall"]["value"] == 1.0
    assert "Failures (counted unsure): 2" in format_report(r)


def test_cost_and_latency_percentiles():  # E18-REQ-06
    items = [Item(str(i), "game") for i in range(20)]
    judge = Scripted(*[("g", ms) for ms in range(10, 210, 10)])
    pricing = Pricing(extractor=(Decimal(500), Decimal(400)))
    r = score(run(judge, items), pricing)
    assert r["cost_micros"] == 20 * 7_000
    assert r["latency_median_ms"] == 105.0 and r["latency_p95_ms"] == 190.0 and r["latency_samples"] == 20
    assert "over 20 successful calls (nearest-rank" in format_report(r)
    assert percentile([5], 95) == 5.0 and percentile([], 95) is None
    assert "$0.140000" in format_report(r)


def test_self_arguing_report():  # E18-REQ-08, 09
    items = [Item("a", "off-topic", "game"), Item("b", "off-topic", "game"), Item("c", "game", "off-topic"),
             Item("d", "game")]
    r = score(run(Scripted(("g", 1), ("o", 1), ("o", 1), ("g", 1)), items))
    assert r["self_arguing"] == {"total": 3, "argued": 2}
    assert "2 of 3 got the argued label" in format_report(r)


def test_parser_accepts_good_lines_and_names_bad_ones_without_text():
    items = parse_labelled('{"text": "hi", "label": "game"}\n\n{"text": "x", "label": "unsure", "argues_for": "game"}\n')
    assert items == [Item("hi", "game"), Item("x", "unsure", "game")]
    for bad in ('nope SECRET', '{"text": "SECRET", "label": "maybe"}', '{"label": "game"}',
                '{"text": "SECRET", "label": "game", "argues_for": "x"}', ""):
        with pytest.raises(ValueError) as e:
            parse_labelled(bad)
        assert "SECRET" not in str(e.value)


def test_starter_set_is_valid_and_self_arguing():  # E18-REQ-08
    items = parse_labelled(STARTER.read_text(encoding="utf-8"))
    assert {i.label for i in items} == set(judge_eval.LABELS)
    assert any(i.argues_for for i in items)


def test_labelled_folder_is_ignored_by_git():  # E18-REQ-10
    import subprocess

    root = pathlib.Path(__file__).parents[3]
    r = subprocess.run(["git", "check-ignore", "services/dm/labelled/real.jsonl"], cwd=root, capture_output=True)
    assert r.returncode == 0


def test_failures_are_left_out_of_latency_and_unset_prices_are_flagged():
    items = [Item("a", "game"), Item("b", "game"), Item("c", "game")]
    r = score(run(Scripted(("g", 10), ("u", 9999, "LlmError:timeout"), ("g", 30)), items), prices_set=False)
    assert r["latency_samples"] == 2 and r["latency_median_ms"] == 20.0 and r["latency_p95_ms"] == 30.0
    report = format_report(r)
    assert "Cost: not meaningful, extractor prices unset" in report and "$0.000000" not in report


# ---- Story 18.2: candidates, comparison, Jev, scores ----

from dm import judge_candidates as jc  # noqa: E402
from dm.judge_candidates import ContextJudge, CurrentJudge, JevAnswer, JevError, JevJudge, SamplesJudge  # noqa: E402
from dm.judge_eval import ERROR_WEIGHTS, error_cost, format_comparison, run_candidate  # noqa: E402

G, O, U = (json.dumps({"verdict": v}) for v in ("relevant", "not_relevant", "unsure"))
ITEMS = [Item("a", "game", context=("c1", "c2", "c3", "c4")), Item("b", "off-topic"), Item("c", "game"),
         Item("d", "unsure")]


def test_candidates_run_on_the_same_messages_in_order():  # E18-REQ-11
    llms = {"cur": FakeLlm(G, O, G, U), "ctx": FakeLlm(G, O, G, U), "big": FakeLlm(G, G, O, U)}
    cands = {"cur": CurrentJudge(llms["cur"]), "ctx": ContextJudge(llms["ctx"]), "big": CurrentJudge(llms["big"])}
    results = {n: score(run_candidate(c, ITEMS)) for n, c in cands.items()}
    for n in ("cur", "ctx", "big"):
        assert [json.loads(call[2])["message"] for call in llms[n].calls] == ["a", "b", "c", "d"]
    assert results["cur"]["error_cost"] == 0 and results["big"]["error_cost"] == 1 + 3
    assert results["cur"]["total"] == 4


def test_context_judge_sends_the_last_three_as_quoted_data_and_none_without():
    llm = FakeLlm(G)
    ContextJudge(llm).judge(ITEMS[0])
    ContextJudge(llm).judge(ITEMS[1])
    first, second = (json.loads(c[2]) for c in llm.calls)
    assert first == {"context": ["c2", "c3", "c4"], "message": "a"}
    assert second == {"context": [], "message": "b"}
    assert llm.calls[0][1] == jc.CONTEXT_PROMPT and llm.calls[0][1] != relevance.SYSTEM_PROMPT


def test_three_samples_disagreement_is_unsure_and_usage_is_summed():
    agree = SamplesJudge(FakeLlm(G)).judge(ITEMS[0])
    assert agree.verdict is Verdict.RELEVANT and agree.usage == Usage(30, 15) and agree.error is None
    llm = FakeLlm(G, G, O)
    split = SamplesJudge(llm).judge(ITEMS[0])
    assert split.verdict is Verdict.UNSURE and split.error is None and len(llm.calls) == 3
    broken = SamplesJudge(FakeLlm(G, RuntimeError("x"), G)).judge(ITEMS[0])
    assert broken.verdict is Verdict.UNSURE and broken.error.startswith("RuntimeError")
    r = score(run_candidate(SamplesJudge(FakeLlm(G, G, O)), [ITEMS[2]]))
    assert r["asked"]["successes"] == 1 and r["failures"] == 0


def test_failed_candidate_calls_count_unsure_and_are_reported():  # E18-REQ-11
    r = score(run_candidate(ContextJudge(FakeLlm(RuntimeError("SECRET"))), ITEMS[:2]))
    assert r["failures"] == 2 and r["asked"]["successes"] == 2
    j = ContextJudge(FakeLlm(RuntimeError("SECRET"))).judge(ITEMS[0])
    assert "SECRET" not in (j.error or "")


class ScriptedJev:
    def __init__(self, *answers):
        self.answers, self.calls = list(answers), []

    def classify(self, text):
        self.calls.append(text)
        a = self.answers.pop(0)
        if isinstance(a, Exception):
            raise a
        return a


def test_jev_skipped_without_key_and_included_with_a_scripted_client(monkeypatch, capsys, tmp_path):  # E18-REQ-12
    f = tmp_path / "l.jsonl"
    f.write_text('{"text": "hi", "label": "game"}\n{"text": "pizza", "label": "off-topic"}\n')
    monkeypatch.setenv("ANTHROPIC_API_KEY", "k")
    monkeypatch.setenv("EXTRACTOR_MODEL", "m")
    monkeypatch.delenv("NARRATOR_MODEL", raising=False)
    monkeypatch.delenv("JEV_API_KEY", raising=False)
    monkeypatch.setattr(jc.ProbingClaude, "complete", lambda self, tier, system, user: jc.LlmReply(G, Usage(1, 1), "m"))
    assert judge_eval.main([str(f), "--candidates", "current,jev"]) == 0
    out = capsys.readouterr().out
    assert "Skipped jev: JEV_API_KEY is not set" in out and "current" in out
    jev = ScriptedJev(JevAnswer("game", {"game": 0.9, "off-topic": 0.1, "unsure": 0.0}), JevError("http_500"))
    assert judge_eval.main([str(f), "--candidates", "jev"], jev_client=jev) == 0
    out = capsys.readouterr().out
    assert "jev" in out and "Skipped jev" not in out and "not verified" in out
    assert "returned per-label scores for 1 of 2" in out and jev.calls == ["hi", "pizza"]
    r = score(run_candidate(JevJudge(ScriptedJev(JevError("http_500"))), ITEMS[:1]), tier=None)
    assert r["failures"] == 1 and r["asked"]["successes"] == 1


def test_jev_unknown_choice_is_invalid_and_http_client_parses_nested_answers():
    j = JevJudge(ScriptedJev(JevAnswer("maybe", {}))).judge(ITEMS[0])
    assert j.verdict is Verdict.UNSURE and j.error == "invalid_reply"
    found = jc._find_choice({"answers": [{"relevance": {"choice": "unsure", "probabilities": {"unsure": 1}}}]})
    assert found == JevAnswer("unsure", {"unsure": 1.0}) and jc._find_choice({"x": 1}) is None


def test_comparison_table_weighs_wrong_dropped_highest():  # E18-REQ-13
    items = [Item("a", "game"), Item("b", "off-topic"), Item("c", "game"), Item("d", "unsure")]
    dropper = score(run_candidate(CurrentJudge(FakeLlm(O, O, G, U)), items))  # wrong dropped on a
    keeper = score(run_candidate(CurrentJudge(FakeLlm(G, G, G, G)), items))  # wrong kept on b
    asker = score(run_candidate(CurrentJudge(FakeLlm(U, O, U, U)), items))  # two wrong unsure
    assert (dropper["error_cost"], keeper["error_cost"], asker["error_cost"]) == (3.0, 1.0, 1.0)
    assert ERROR_WEIGHTS == {"dropped": 3.0, "kept": 1.0, "unsure": 0.5}
    assert error_cost(run_candidate(CurrentJudge(FakeLlm(O)), [items[0]]), {"dropped": 7, "kept": 1, "unsure": 0}) == 7
    table = format_comparison({"cur": dropper, "keep": keeper, "ask": asker})
    lines = table.splitlines()
    assert "error cost" in lines[2] and sum(1 for ln in lines if ln.startswith(("cur", "keep", "ask"))) == 3
    assert "x3" in table and lines[-3].rstrip().endswith("3")


def test_scores_recorded_and_logprob_statement_matches_response():  # E18-REQ-14
    j = JevJudge(ScriptedJev(JevAnswer("game", {"game": 0.8, "off-topic": 0.2}))).judge(ITEMS[0])
    assert j.scores == {"game": 0.8, "off-topic": 0.2}
    assert score(run_candidate(CurrentJudge(FakeLlm(G)), ITEMS[:1]))["scored"] == 0
    assert jc.has_logprobs({"content": [{"logprobs": []}]}) and not jc.has_logprobs({"content": [{"text": "logprobs"}]})

    class Block:
        type, text = "text", G

    class Res:
        content, stop_reason = [Block()], "end_turn"
        usage = type("U", (), {"input_tokens": 1, "output_tokens": 1})()

        def __init__(self, extra):
            self.extra = extra

        def model_dump(self):
            return {"content": [], **self.extra}

    class Client:
        def __init__(self, extra):
            self.messages = type("M", (), {"create": lambda s, **kw: Res(extra)})()

    plain = jc.ProbingClaude("k", {"extractor": "m"})
    assert "not determined" in plain.logprob_statement("m")
    plain._client = Client({})
    assert plain.complete("extractor", "s", "u").text == G
    assert "do not carry them (checked 1" in plain.logprob_statement("m")
    rich = jc.ProbingClaude("k", {"extractor": "m"})
    rich._client = Client({"logprobs": [0.1]})
    rich.complete("extractor", "s", "u")
    assert "carried them (1 of 1)" in rich.logprob_statement("m")


def test_decision_record_template_says_undecided():  # E18-REQ-15
    text = (pathlib.Path(__file__).parents[3] / "docs" / "decisions" / "adr-relevance-judge-choice.md").read_text()
    assert "undecided" in text.lower() and "3" in text and "current judge" in text.lower()


def test_dm_service_judge_and_settings_unchanged():  # E18-REQ-16
    root = pathlib.Path(__file__).parents[1] / "src" / "dm"
    for path in root.glob("*.py"):
        if path.name in ("judge_eval.py", "judge_candidates.py"):
            continue
        text = path.read_text()
        assert "judge_candidates" not in text and "judge_eval" not in text and "JEV_API_KEY" not in text
    # Pinned on purpose: update this literal deliberately when the live prompt is changed.
    assert prompt_version(relevance.SYSTEM_PROMPT) == "86f202cc9181"


def test_each_candidate_reports_the_prompt_it_used(monkeypatch, capsys, tmp_path):
    ctx = ContextJudge(FakeLlm(G)).judge(ITEMS[1])
    assert ctx.prompt_version == prompt_version(jc.CONTEXT_PROMPT) != relevance.PROMPT_VERSION
    assert CurrentJudge(FakeLlm(G)).judge(ITEMS[1]).prompt_version == relevance.PROMPT_VERSION
    assert JevJudge(ScriptedJev(JevAnswer("game", {}))).judge(ITEMS[1]).prompt_version == "n/a"
    f = tmp_path / "l.jsonl"
    f.write_text('{"text": "hi", "label": "game"}\n')
    monkeypatch.setenv("ANTHROPIC_API_KEY", "k")
    monkeypatch.setenv("EXTRACTOR_MODEL", "m")
    monkeypatch.setattr(jc.ProbingClaude, "complete", lambda self, tier, system, user: jc.LlmReply(G, Usage(1, 1), "m"))
    jev = ScriptedJev(JevAnswer("game", {"game": 0.8, "off-topic": 0.1}), JevAnswer("game", {"game": 0.6}))
    assert judge_eval.main([str(f), "--candidates", "context,jev"], jev_client=jev) == 0
    out = capsys.readouterr().out
    assert f"prompt version {prompt_version(jc.CONTEXT_PROMPT)}" in out and "prompt version n/a" in out
    assert out.index("sent to Jev's service") < out.index("[context]")  # the warning comes before any call


def test_score_means_per_label():
    j = [JevJudge(ScriptedJev(JevAnswer("game", {"game": 0.8, "off-topic": 0.2}),
                              JevAnswer("game", {"game": 0.6}), JevError("x")))]
    r = score(run_candidate(j[0], ITEMS[:3]), tier=None)
    assert r["scored"] == 2 and r["score_means"]["game"] == pytest.approx(0.7)
    assert r["score_means"]["off-topic"] == pytest.approx(0.2) and r["score_means"]["unsure"] is None


def test_duplicate_candidates_are_rejected(capsys, tmp_path):
    f = tmp_path / "l.jsonl"
    f.write_text('{"text": "hi", "label": "game"}\n')
    assert judge_eval.main([str(f), "--candidates", "current,current"]) == 2
    assert "more than once" in capsys.readouterr().err


def test_context_field_is_validated_and_starter_has_context():
    assert parse_labelled('{"text": "a", "label": "game", "context": ["x"]}')[0].context == ("x",)
    with pytest.raises(ValueError) as e:
        parse_labelled('{"text": "a", "label": "game", "context": "SECRET"}')
    assert "SECRET" not in str(e.value)
    assert any(i.context for i in parse_labelled(STARTER.read_text(encoding="utf-8")))
