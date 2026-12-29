"""Model-call cost and the limits on it (E03-REQ-32..35). Cost is computed in code from configured
per-million-token prices and the tokens the provider reported; the model never sees any of it."""

import math
from dataclasses import dataclass
from decimal import Decimal

from dm.llm import Usage

DEFAULT_CEILING_MICROS = 5_000_000  # $5.00
DEFAULT_CALL_CAP = 3


@dataclass(frozen=True)
class Pricing:
    """Dollars per million tokens, as (input, output), per tier. A price of 0 makes calls free."""

    narrator: tuple[Decimal, Decimal] = (Decimal(0), Decimal(0))
    extractor: tuple[Decimal, Decimal] = (Decimal(0), Decimal(0))

    def cost_micros(self, tier: str, usage: Usage | None) -> int:
        """tokens times price per million is micro-dollars; rounded up to a whole micro-dollar."""
        if usage is None:
            return 0
        price_in, price_out = getattr(self, tier)
        exact = usage.input_tokens * price_in + usage.output_tokens * price_out
        return max(0, math.ceil(exact))


@dataclass(frozen=True)
class Limits:
    ceiling_micros: int = DEFAULT_CEILING_MICROS
    call_cap: int = DEFAULT_CALL_CAP
