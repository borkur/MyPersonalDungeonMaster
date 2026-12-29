"""Settings read only from environment variables (AD-12)."""

import os
from dataclasses import dataclass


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
    # Model id for the narrator tier. Optional; empty means no session can start.
    narrator_model: str = ""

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
        return cls(
            **values,
            cors_origins=extra,
            creator_allowlist=allow,
            narrator_model=os.environ.get("NARRATOR_MODEL", "").strip(),
        )
