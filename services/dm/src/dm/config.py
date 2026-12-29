"""Settings read only from environment variables (AD-12)."""

import os
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

from dm.spend import DEFAULT_CALL_CAP, DEFAULT_CEILING_MICROS, Limits, Pricing


class ConfigError(RuntimeError):
    pass


@dataclass(frozen=True)
class Settings:
    supabase_url: str
    supabase_service_role_key: str
    supabase_anon_key: str
    public_base_url: str
    anthropic_api_key: str
    extractor_model: str
    # Extra browser origins allowed besides the one in public_base_url. Optional.
    cors_origins: tuple[str, ...] = ()
    # Emails allowed to create a table, lowercased. Optional; empty means no one can.
    creator_allowlist: tuple[str, ...] = ()
    # Emails of the site owner(s), lowercased. Optional; empty means no one is an admin.
    admin_emails: tuple[str, ...] = ()
    # Model id for the narrator tier. Optional; empty means no session can start.
    narrator_model: str = ""
    # Cost of model calls and the limits on it. Optional; unset prices count cost as zero.
    pricing: Pricing = Pricing()
    limits: Limits = Limits()

    @classmethod
    def from_env(cls) -> "Settings":
        names = {
            "supabase_url": "SUPABASE_URL",
            "supabase_service_role_key": "SUPABASE_SERVICE_ROLE_KEY",
            "supabase_anon_key": "SUPABASE_ANON_KEY",
            "public_base_url": "PUBLIC_BASE_URL",
            "anthropic_api_key": "ANTHROPIC_API_KEY",
            "extractor_model": "EXTRACTOR_MODEL",
        }
        values = {k: os.environ.get(v, "").strip() for k, v in names.items()}
        missing = [names[k] for k, v in values.items() if not v]
        if missing:
            raise ConfigError("missing environment variables: " + ", ".join(missing))
        values["public_base_url"] = values["public_base_url"].rstrip("/")
        values["supabase_url"] = values["supabase_url"].rstrip("/")
        extra = tuple(
            o.strip() for o in os.environ.get("CORS_ORIGINS", "").split(",") if o.strip()
        )
        allow = tuple(
            e.strip().lower()
            for e in os.environ.get("CREATOR_ALLOWLIST", "").split(",")
            if e.strip()
        )
        admins = tuple(
            e.strip().lower()
            for e in os.environ.get("ADMIN_EMAILS", "").split(",")
            if e.strip()
        )
        return cls(
            **values,
            admin_emails=admins,
            cors_origins=extra,
            creator_allowlist=allow,
            narrator_model=os.environ.get("NARRATOR_MODEL", "").strip(),
            pricing=_pricing(),
            limits=_limits(),
        )


def _decimal(name: str) -> Decimal | None:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return None
    try:
        value = Decimal(raw)
    except InvalidOperation:
        raise ConfigError(f"{name} is not a number") from None
    if not value.is_finite() or value < 0:
        raise ConfigError(f"{name} must be zero or more")
    return value


def prices_unset() -> bool:
    names = ("NARRATOR_INPUT_PRICE", "NARRATOR_OUTPUT_PRICE", "EXTRACTOR_INPUT_PRICE", "EXTRACTOR_OUTPUT_PRICE")
    return any(_decimal(n) is None for n in names)


def _pricing() -> Pricing:
    def price(name: str) -> Decimal:
        return _decimal(name) or Decimal(0)

    return Pricing(
        narrator=(price("NARRATOR_INPUT_PRICE"), price("NARRATOR_OUTPUT_PRICE")),
        extractor=(price("EXTRACTOR_INPUT_PRICE"), price("EXTRACTOR_OUTPUT_PRICE")),
    )


def _limits() -> Limits:
    ceiling = _decimal("SESSION_SPEND_CEILING")
    raw_cap = os.environ.get("TURN_CALL_CAP", "").strip()
    try:
        cap = int(raw_cap) if raw_cap else DEFAULT_CALL_CAP
    except ValueError:
        raise ConfigError("TURN_CALL_CAP is not a whole number") from None
    if cap < 0:
        raise ConfigError("TURN_CALL_CAP must be zero or more")
    micros = DEFAULT_CEILING_MICROS if ceiling is None else int(ceiling * 1_000_000)
    return Limits(micros, cap)
