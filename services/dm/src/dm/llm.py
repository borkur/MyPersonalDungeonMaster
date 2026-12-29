"""The provider-agnostic LLM port (AD-4). Extractor and narrator tiers; the Claude adapter is first.

The model has no tools. It returns text, and code checks that text against a schema (AD-5).
Model ids come from configuration and are never hard-coded here.
"""

from dataclasses import dataclass
from typing import Literal, Protocol

Tier = Literal["extractor", "narrator"]


class LlmError(Exception):
    """The provider call failed. Carries no message text."""


@dataclass(frozen=True)
class Usage:
    input_tokens: int
    output_tokens: int


@dataclass(frozen=True)
class LlmReply:
    text: str
    usage: Usage
    model: str = ""  # the model id that answered


class LlmPort(Protocol):
    def complete(self, tier: Tier, system: str, user: str) -> LlmReply:
        """One model call, no tools, no retries. Raises LlmError on any failure."""


class ClaudeAdapter:
    """Claude through the Anthropic SDK. One call per `complete`: the SDK's own retries are off.

    No `thinking` setting is sent: the models disagree on how to turn it off (some reject `disabled`).
    `max_tokens` leaves room for whatever thinking a model does before it writes the short answer."""

    def __init__(
        self,
        api_key: str,
        models: dict[str, str],
        timeout: float = 20.0,
        max_tokens: int = 512,
        tier_max_tokens: dict[str, int] | None = None,
        tier_timeouts: dict[str, float] | None = None,
    ):
        import anthropic

        self._client = anthropic.Anthropic(api_key=api_key, max_retries=0, timeout=timeout)
        self._models = dict(models)
        self._max_tokens = max_tokens
        self._tier_max_tokens = dict(tier_max_tokens or {})
        self._tier_timeouts = dict(tier_timeouts or {})

    def complete(self, tier: Tier, system: str, user: str) -> LlmReply:
        model = self._models.get(tier)
        if not model:
            raise LlmError("no_model_for_tier")
        try:
            res = self._client.messages.create(
                model=model,
                max_tokens=self._tier_max_tokens.get(tier, self._max_tokens),
                system=system,
                messages=[{"role": "user", "content": user}],
                **({"timeout": self._tier_timeouts[tier]} if tier in self._tier_timeouts else {}),
            )
            text = "".join(b.text for b in res.content if getattr(b, "type", None) == "text")
            usage = Usage(res.usage.input_tokens, res.usage.output_tokens)
            stop = res.stop_reason
        except Exception as exc:
            raise LlmError(type(exc).__name__) from None
        if not text:
            raise LlmError(f"empty_reply:{stop}")  # says why: out of tokens, a refusal, no text block
        return LlmReply(text, usage, model)


class FakeLlm:
    """For tests: replays scripted replies (a string, or an exception to raise) and records calls."""

    def __init__(self, *replies: "str | Exception"):
        self._replies = list(replies)
        self.calls: list[tuple[Tier, str, str]] = []

    def complete(self, tier: Tier, system: str, user: str) -> LlmReply:
        self.calls.append((tier, system, user))
        reply = self._replies.pop(0) if len(self._replies) > 1 else self._replies[0]
        if isinstance(reply, Exception):
            raise reply
        return LlmReply(reply, Usage(10, 5), f"fake-{tier}")
