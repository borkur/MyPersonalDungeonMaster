"""The decision log (E17-REQ-08..16): best-effort entries for the admin view. Never raises, and
logs hold labels and counts only, never entry text."""

import logging
from dataclasses import replace
from uuid import UUID

from dm.llm import Usage
from dm.spend import Pricing
from dm.tables import Decision, TableStore

log = logging.getLogger("dm")

TEXT_MAX = 30_000


def record(store: TableStore, entry: Decision) -> None:
    """Cut input and output to TEXT_MAX characters (marking the entry cut) and store it. Never raises."""
    try:
        cut = entry.cut
        text = {}
        for field in ("input", "output"):
            value = getattr(entry, field)
            if value is not None and len(value) > TEXT_MAX:
                value, cut = value[:TEXT_MAX], True
            text[field] = value
        store.record_decision(replace(entry, cut=cut, **text))
    except Exception as exc:
        log.error(
            "decision_record_failed",
            extra={"fields": {"table_id": str(entry.table_id), "kind": entry.kind, "error": type(exc).__name__}},
        )


def record_call(
    store: TableStore, pricing: Pricing, table_id: UUID, session_id: UUID | None, kind: str, tier: str,
    model: str, input: str, output: str | None, usage: Usage | None, outcome: str, error: str | None,
    prompt_version: str | None = None,
) -> None:
    """One model call. A failed call or invalid output stores the error label and no output."""
    try:
        entry = Decision(
            table_id, session_id, kind, tier, model, input, output if error is None else None,
            usage.input_tokens if usage else 0, usage.output_tokens if usage else 0,
            pricing.cost_micros(tier, usage), outcome, error, False, prompt_version,
        )
    except Exception as exc:
        log.error(
            "decision_record_failed",
            extra={"fields": {"table_id": str(table_id), "kind": kind, "error": type(exc).__name__}},
        )
        return
    record(store, entry)


def record_stop(store: TableStore, table_id: UUID, session_id: UUID | None, kind: str, tier: str, cause: str) -> None:
    """A ceiling or cap stop: no call was made, so no input or output."""
    record(store, Decision(table_id, session_id, kind, tier, "", None, None, 0, 0, 0, cause, cause))
