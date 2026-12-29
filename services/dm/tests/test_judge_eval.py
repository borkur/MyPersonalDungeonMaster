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
