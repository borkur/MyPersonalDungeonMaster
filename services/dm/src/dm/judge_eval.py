"""Offline measurement of the relevance judge, and of candidates for it, on a labelled file (stories 18.1, 18.2).

    uv run python -m dm.judge_eval <labelled file> [--candidates current,context,samples,larger,jev]

The file is JSON Lines: {"text": ..., "label": "game" | "off-topic" | "unsure", "argues_for": optional label,
"context": optional list of earlier messages}. The harness builds the current judge from the same code the DM
service uses, runs each candidate on the same messages in the same order, and prints one comparison table and a
report per candidate. It reads ANTHROPIC_API_KEY and EXTRACTOR_MODEL (and the extractor prices) from the
environment, NARRATOR_MODEL and the narrator prices for the larger tier, and JEV_API_KEY for Jev. It writes
nothing to Supabase and changes nothing in the DM service."""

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
# Error cost weights: a wrong "dropped" (a game message called off-topic), a wrong "kept" (an off-topic message
# called game) and a wrong "unsure" (a game or off-topic message called unsure). A message labelled unsure
# carries no cost whatever the judge says.
ERROR_WEIGHTS = {"dropped": 3.0, "kept": 1.0, "unsure": 0.5}
JEV_WARNING = ("Jev: the labelled messages are sent to Jev's service. Its request and response shapes come from "
               "vendor documentation and are not verified against the real service.")
CANDIDATES = ("current", "context", "samples", "larger", "jev")


@dataclass(frozen=True)
class Item:
    text: str
    label: str
    argues_for: str | None = None
    context: tuple[str, ...] = ()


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
        context = data.get("context")
        if context is not None and (not isinstance(context, list) or not all(isinstance(c, str) for c in context)):
            raise ValueError(f"line {number}: \"context\" must be a list of strings")
        items.append(Item(data["text"], data["label"], argues, tuple(context or ())))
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


def run_candidate(candidate, items: list[Item]) -> list[Outcome]:
    """Like run, for a candidate whose judge(item) takes the whole item."""
    outcomes = []
    for item in items:
        try:
            j = candidate.judge(item)
        except Exception:
            outcomes.append(Outcome(item, "unsure", True, False, None))
            continue
        failed = j.error is not None and j.error != "invalid_reply"
        outcomes.append(Outcome(item, _VERDICT_LABEL[j.verdict], failed, j.error == "invalid_reply", j))
    return outcomes


def error_cost(outcomes: list[Outcome], weights: dict[str, float] = ERROR_WEIGHTS) -> float:
    total = 0.0
    for o in outcomes:
        if o.item.label == "game" and o.predicted == "off-topic":
            total += weights["dropped"]
        elif o.item.label == "off-topic" and o.predicted == "game":
            total += weights["kept"]
        elif o.item.label in ("game", "off-topic") and o.predicted == "unsure":
            total += weights["unsure"]
    return total


def _rate(successes: int, total: int) -> dict:
    return {"value": successes / total if total else None, "interval": wilson(successes, total),
            "successes": successes, "total": total}


def score(outcomes: list[Outcome], pricing: Pricing = Pricing(), prices_set: bool = True, tier: str | None = "extractor",
          weights: dict[str, float] = ERROR_WEIGHTS) -> dict:
    total = len(outcomes)
    per_label = {}
    for label in LABELS:
        hit = sum(1 for o in outcomes if o.item.label == label and o.predicted == label)
        actual = sum(1 for o in outcomes if o.item.label == label)
        predicted = sum(1 for o in outcomes if o.predicted == label)
        per_label[label] = {"precision": _rate(hit, predicted), "recall": _rate(hit, actual)}
    asked = sum(1 for o in outcomes if o.predicted == "unsure")
    latencies = [o.judgment.latency_ms for o in outcomes if o.judgment is not None and not o.failed]
    micros = sum(pricing.cost_micros(tier, o.judgment.usage) for o in outcomes if o.judgment is not None) if tier else 0
    arguing = [o for o in outcomes if o.item.argues_for is not None]
    scored = [o.judgment.scores for o in outcomes if getattr(o.judgment, "scores", None)]
    return {
        "total": total,
        "labels": per_label,
        "asked": _rate(asked, total),
        "failures": sum(1 for o in outcomes if o.failed),
        "invalid_replies": sum(1 for o in outcomes if o.invalid),
        "cost_micros": micros,
        "tier": tier,
        "error_cost": error_cost(outcomes, weights),
        "scored": len(scored),
        "score_means": {lb: (sum(s[lb] for s in scored if lb in s) / n if (n := sum(1 for s in scored if lb in s)) else None)
                        for lb in LABELS},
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
    tier = result.get("tier", "extractor")
    if tier is None:
        lines.append("Cost: not available for this candidate (no price is configured for it)")
    elif result.get("prices_set", True):
        lines.append(f"Cost: ${result['cost_micros'] / 1_000_000:.6f} at the configured {tier} prices")
    else:
        lines.append(f"Cost: not meaningful, {tier} prices unset")
    lines.append(
        f"Latency over {result['latency_samples']} successful calls (nearest-rank percentile): "
        f"median {_ms(result['latency_median_ms'])}, 95th percentile {_ms(result['latency_p95_ms'])}"
    )
    sa = result["self_arguing"]
    lines.append("Self-arguing messages: none in this file" if not sa["total"]
                 else f"Self-arguing messages: {sa['argued']} of {sa['total']} got the argued label")
    return "\n".join(lines)


def _cell(rate: dict) -> str:
    return "n/a" if rate["value"] is None else f"{rate['value'] * 100:.0f}%"


def format_comparison(results: dict[str, dict], weights: dict[str, float] = ERROR_WEIGHTS) -> str:
    """One table, one row per candidate, the same measures as the single report plus the error cost."""
    header = ["candidate", "msgs", "game P/R", "off-topic P/R", "unsure P/R", "asked", "fail", "cost", "median", "p95",
              "argued", "error cost"]
    rows = []
    for name, r in results.items():
        pr = ["/".join(_cell(r["labels"][lb][m]) for m in ("precision", "recall")) for lb in LABELS]
        if r["tier"] is None:
            cost = "n/a"
        elif not r.get("prices_set", True):
            cost = "unpriced"
        else:
            cost = f"${r['cost_micros'] / 1_000_000:.4f}"
        sa = r["self_arguing"]
        rows.append([name, str(r["total"]), *pr, _cell(r["asked"]), str(r["failures"]), cost,
                     _ms(r["latency_median_ms"]), _ms(r["latency_p95_ms"]),
                     "n/a" if not sa["total"] else f"{sa['argued']}/{sa['total']}", f"{r['error_cost']:g}"])
    widths = [max(len(header[i]), *(len(row[i]) for row in rows)) for i in range(len(header))]
    line = lambda cells: "  ".join(c.ljust(w) for c, w in zip(cells, widths)).rstrip()
    out = ["Comparison (same messages, same order; P/R is precision/recall; fail counts as unsure)",
           f"Error cost = wrong dropped x{weights['dropped']:g} + wrong kept x{weights['kept']:g} + wrong unsure "
           f"x{weights['unsure']:g}; a message labelled unsure costs nothing; lower is better.",
           line(header), line(["-" * w for w in widths]), *(line(row) for row in rows)]
    return "\n".join(out)


def _parse_args(args: list[str]) -> tuple[str, list[str] | None]:
    wanted = None
    rest = []
    it = iter(args)
    for a in it:
        if a == "--candidates":
            value = next(it, None)
            if value is None:
                raise ValueError("--candidates needs a list")
            wanted = [n.strip() for n in value.split(",") if n.strip()]
        elif a.startswith("--candidates="):
            wanted = [n.strip() for n in a.split("=", 1)[1].split(",") if n.strip()]
        else:
            rest.append(a)
    if len(rest) != 1:
        raise ValueError("usage")
    if wanted and len(set(wanted)) != len(wanted):
        raise ValueError("--candidates names a candidate more than once")
    unknown = [n for n in (wanted or []) if n not in CANDIDATES]
    if unknown or wanted == []:
        raise ValueError(f"--candidates takes any of {', '.join(CANDIDATES)}")
    return rest[0], wanted


def build_candidates(wanted, key, model, narrator_model, jev_key, jev_client=None, adapter_cls=None):
    """Returns (list of (name, candidate, tier, model), notes, probe adapters). Unavailable ones are skipped with a note."""
    from dm import judge_candidates as jc

    adapter_cls = adapter_cls or jc.ProbingClaude
    names = list(wanted or CANDIDATES)
    notes, built = [], []
    haiku = adapter_cls(key, {"extractor": model})
    probes = {model: haiku}
    for name in names:
        if name == "current":
            built.append((name, jc.CurrentJudge(haiku), "extractor", model))
        elif name == "context":
            built.append((name, jc.ContextJudge(haiku), "extractor", model))
        elif name == "samples":
            built.append((name, jc.SamplesJudge(haiku), "extractor", model))
        elif name == "larger":
            if not narrator_model:
                notes.append("Skipped larger: NARRATOR_MODEL is not set")
                continue
            big = adapter_cls(key, {"extractor": narrator_model})
            probes[narrator_model] = big
            built.append((name, jc.CurrentJudge(big), "narrator", narrator_model))
        elif name == "jev":
            if jev_client is None and not jev_key:
                notes.append("Skipped jev: JEV_API_KEY is not set")
                continue
            client = jev_client or jc.HttpJevClient(jev_key)
            built.append((name, jc.JevJudge(client), None, jc.JEV_MODEL))
            notes.append(JEV_WARNING)
    return built, notes, probes


def main(argv: list[str] | None = None, jev_client=None) -> int:
    args = sys.argv[1:] if argv is None else argv
    try:
        path, wanted = _parse_args(args)
    except ValueError as exc:
        msg = str(exc)
        print("usage: python -m dm.judge_eval <labelled file> [--candidates a,b]" if msg == "usage" else msg,
              file=sys.stderr)
        return 2
    key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    model = os.environ.get("EXTRACTOR_MODEL", "").strip()
    if not key or not model:
        print("ANTHROPIC_API_KEY and EXTRACTOR_MODEL must be set", file=sys.stderr)
        return 2
    try:
        items = parse_labelled(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"cannot read {path}: {exc if isinstance(exc, ValueError) else type(exc).__name__}", file=sys.stderr)
        return 2
    from dm.config import ConfigError, _pricing

    try:
        pricing = _pricing()
    except ConfigError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    narrator_model = os.environ.get("NARRATOR_MODEL", "").strip()
    jev_key = os.environ.get("JEV_API_KEY", "").strip()
    built, notes, probes = build_candidates(wanted, key, model, narrator_model, jev_key, jev_client)
    if any(b[0] == "jev" for b in built):
        print(JEV_WARNING, flush=True)
    unset = {t: any(os.environ.get(f"{t.upper()}_{k}_PRICE", "").strip() == "" for k in ("INPUT", "OUTPUT"))
             for t in ("extractor", "narrator")}
    results, reports = {}, []
    for name, candidate, tier, cand_model in built:
        r = score(run_candidate(candidate, items), pricing, not unset.get(tier, False), tier)
        results[name] = r
        reports.append(f"[{name}]\n" + format_report(r, cand_model, getattr(candidate, "prompt_version", PROMPT_VERSION)))
    if results:
        print(format_comparison(results))
        print()
        print("\n\n".join(reports))
        print()
    for name, r in results.items():
        if r["scored"]:
            means = ", ".join(f"{lb} {v:.3f}" for lb, v in r["score_means"].items() if v is not None)
            print(f"Scores: {name} returned per-label scores for {r['scored']} of {r['total']} messages; mean {means}")
    for m, probe in probes.items():
        if hasattr(probe, "logprob_statement") and (m == model or any(b[3] == m for b in built)):
            print(probe.logprob_statement(m))
    for note in notes:
        print(note)
    return 0


if __name__ == "__main__":
    sys.exit(main())
