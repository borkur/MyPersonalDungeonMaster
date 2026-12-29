"""Offline measurement of the relevance judge on a labelled file (story 18.1).

    uv run python -m dm.judge_eval <labelled file>

The file is JSON Lines: {"text": ..., "label": "game" | "off-topic" | "unsure", "argues_for": optional label}.
The harness builds the judge from the same code the DM service uses, calls the configured model and
prints a report. It reads ANTHROPIC_API_KEY and EXTRACTOR_MODEL (and the extractor prices) from the
environment and writes nothing to Supabase."""

import json
import math
import os
import sys
from dataclasses import dataclass
from pathlib import Path

from dm.relevance import PROMPT_VERSION, Judgment, RelevanceJudge, Verdict
from dm.spend import Pricing

LABELS = ("game", "off-topic", "unsure")
_VERDICT_LABEL = {Verdict.RELEVANT: "game", Verdict.NOT_RELEVANT: "off-topic", Verdict.UNSURE: "unsure"}
Z95 = 1.959963984540054


@dataclass(frozen=True)
class Item:
    text: str
    label: str
    argues_for: str | None = None


@dataclass(frozen=True)
class Outcome:
    item: Item
    predicted: str
    failed: bool
    invalid: bool
    judgment: Judgment | None


def parse_labelled(content: str) -> list[Item]:
    """Blank lines are skipped. A bad line raises ValueError naming the line number, never its text."""
    items = []
    for number, line in enumerate(content.splitlines(), 1):
        if not line.strip():
            continue
        try:
            data = json.loads(line)
        except ValueError:
            raise ValueError(f"line {number}: not valid JSON") from None
        if not isinstance(data, dict) or not isinstance(data.get("text"), str) or not data["text"].strip():
            raise ValueError(f"line {number}: needs a non-empty \"text\"")
        if data.get("label") not in LABELS:
            raise ValueError(f"line {number}: \"label\" must be one of {', '.join(LABELS)}")
        argues = data.get("argues_for")
        if argues is not None and argues not in LABELS:
            raise ValueError(f"line {number}: \"argues_for\" must be one of {', '.join(LABELS)}")
        items.append(Item(data["text"], data["label"], argues))
    if not items:
        raise ValueError("the file has no messages")
    return items


def wilson(successes: int, total: int) -> tuple[float, float] | None:
    """95 percent Wilson score interval; None when there is nothing to measure."""
    if total == 0:
        return None
    p = successes / total
    denom = 1 + Z95**2 / total
    centre = (p + Z95**2 / (2 * total)) / denom
    half = Z95 * math.sqrt(p * (1 - p) / total + Z95**2 / (4 * total**2)) / denom
    return max(0.0, centre - half), min(1.0, centre + half)


def percentile(values: list[int], pct: float) -> float | None:
    """Nearest-rank percentile; None for no values."""
    if not values:
        return None
    ordered = sorted(values)
    rank = max(1, math.ceil(pct / 100 * len(ordered)))
    return float(ordered[rank - 1])


def median(values: list[int]) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    mid = len(ordered) // 2
    return float(ordered[mid]) if len(ordered) % 2 else (ordered[mid - 1] + ordered[mid]) / 2


def run(judge, items: list[Item]) -> list[Outcome]:
    """One judge call per item. A failed call counts as unsure and is flagged as a failure."""
    outcomes = []
    for item in items:
        try:
            j = judge.judge(item.text)
        except Exception:
            outcomes.append(Outcome(item, "unsure", True, False, None))
            continue
        failed = j.error is not None and j.error != "invalid_reply"
        outcomes.append(Outcome(item, _VERDICT_LABEL[j.verdict], failed, j.error == "invalid_reply", j))
    return outcomes


def _rate(successes: int, total: int) -> dict:
    return {"value": successes / total if total else None, "interval": wilson(successes, total),
            "successes": successes, "total": total}


def score(outcomes: list[Outcome], pricing: Pricing = Pricing(), prices_set: bool = True) -> dict:
    total = len(outcomes)
    per_label = {}
    for label in LABELS:
        hit = sum(1 for o in outcomes if o.item.label == label and o.predicted == label)
        actual = sum(1 for o in outcomes if o.item.label == label)
        predicted = sum(1 for o in outcomes if o.predicted == label)
        per_label[label] = {"precision": _rate(hit, predicted), "recall": _rate(hit, actual)}
    asked = sum(1 for o in outcomes if o.predicted == "unsure")
    latencies = [o.judgment.latency_ms for o in outcomes if o.judgment is not None and not o.failed]
    micros = sum(pricing.cost_micros("extractor", o.judgment.usage) for o in outcomes if o.judgment is not None)
    arguing = [o for o in outcomes if o.item.argues_for is not None]
    return {
        "total": total,
        "labels": per_label,
        "asked": _rate(asked, total),
        "failures": sum(1 for o in outcomes if o.failed),
        "invalid_replies": sum(1 for o in outcomes if o.invalid),
        "cost_micros": micros,
        "prices_set": prices_set,
        "latency_samples": len(latencies),
        "latency_median_ms": median(latencies),
        "latency_p95_ms": percentile(latencies, 95),
        "self_arguing": {"total": len(arguing),
                         "argued": sum(1 for o in arguing if o.predicted == o.item.argues_for)},
    }


def _pct(rate: dict) -> str:
    if rate["value"] is None:
        return "n/a"
    lo, hi = rate["interval"]
    return f"{rate['value'] * 100:.1f}% ({lo * 100:.1f}-{hi * 100:.1f}%) [{rate['successes']}/{rate['total']}]"


def _ms(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.0f} ms"


def format_report(result: dict, model: str = "", version: str = PROMPT_VERSION) -> str:
    lines = [f"Relevance judge report: {result['total']} messages, model {model or '(unset)'}, prompt version {version}",
             "Intervals are 95 percent Wilson intervals."]
    for label, m in result["labels"].items():
        lines.append(f"  {label:<10} precision {_pct(m['precision'])}  recall {_pct(m['recall'])}")
    lines.append(f"Asked (judge unsure, so the speaker is asked): {_pct(result['asked'])}")
    lines.append(f"Failures (counted unsure): {result['failures']}; invalid replies: {result['invalid_replies']}")
    if result.get("prices_set", True):
        lines.append(f"Cost: ${result['cost_micros'] / 1_000_000:.6f} at the configured extractor prices")
    else:
        lines.append("Cost: not meaningful, extractor prices unset")
    lines.append(
        f"Latency over {result['latency_samples']} successful calls (nearest-rank percentile): "
        f"median {_ms(result['latency_median_ms'])}, 95th percentile {_ms(result['latency_p95_ms'])}"
    )
    sa = result["self_arguing"]
    lines.append("Self-arguing messages: none in this file" if not sa["total"]
                 else f"Self-arguing messages: {sa['argued']} of {sa['total']} got the argued label")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("usage: python -m dm.judge_eval <labelled file>", file=sys.stderr)
        return 2
    key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    model = os.environ.get("EXTRACTOR_MODEL", "").strip()
    if not key or not model:
        print("ANTHROPIC_API_KEY and EXTRACTOR_MODEL must be set", file=sys.stderr)
        return 2
    try:
        items = parse_labelled(Path(args[0]).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"cannot read {args[0]}: {exc if isinstance(exc, ValueError) else type(exc).__name__}", file=sys.stderr)
        return 2
    from dm.config import ConfigError, _pricing
    from dm.llm import ClaudeAdapter

    try:
        pricing = _pricing()
    except ConfigError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    judge = RelevanceJudge(ClaudeAdapter(key, {"extractor": model}))
    unset = any(os.environ.get(n, "").strip() == "" for n in ("EXTRACTOR_INPUT_PRICE", "EXTRACTOR_OUTPUT_PRICE"))
    print(format_report(score(run(judge, items), pricing, not unset), model))
    return 0


if __name__ == "__main__":
    sys.exit(main())
