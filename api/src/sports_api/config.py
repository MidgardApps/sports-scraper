"""Process settings. A secret is never logged."""

from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from sports_api.settings_vault import vault

_LOOPBACK = ("127.0.0.1", "localhost", "::1")

type EnvProvider = Literal["openai", "anthropic", "gemini"]


class Settings(BaseSettings):
    """Runtime configuration loaded from the environment."""

    # Compose passes a variable that is not set as an empty text.
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", env_ignore_empty=True)

    # It holds the password, so it is not in the printed settings.
    database_url: str = Field(
        default="postgresql+psycopg://sports:sports@127.0.0.1:54330/sports", repr=False
    )
    environment: str = "production"
    # Address people open. The login comes back to it, and a browser may change things only from it.
    public_url: str = "http://127.0.0.1:5173"
    # The OpenID Connect provider. Without an issuer nobody can sign in, and only tokens work.
    oidc_issuer: str = ""
    # Where this service calls the provider, when a browser uses another address for it.
    oidc_internal_url: str = ""
    oidc_client_id: str = "sports-scraper"
    oidc_client_secret: SecretStr = SecretStr("")
    oidc_reader_group: str = "sports-readers"
    oidc_operator_group: str = "sports-operators"
    oidc_admin_group: str = "sports-admins"
    # The service that changes the people of the login server (people_service.py). Without it, the
    # people are managed at the provider.
    people_url: str = ""
    # The page of the login server where a person manages the second factor. Empty without one.
    login_security_url: str = ""
    cors_origins: str = "http://127.0.0.1:5173"
    cache_dir: Path = Path(".cache")
    http_delay_seconds: float = 3.0
    sync_interval_hours: int = Field(default=48, ge=24)
    schedule_enabled: bool = True
    refresh_interval_hours: int = Field(default=24, ge=1)
    local_publish: bool = False
    bind_host: str = "127.0.0.1"
    # LLM_DEFAULT_* serves every use without its own. /ops can replace both.
    llm_default_provider: EnvProvider = "openai"
    llm_default_base_url: str = ""
    llm_default_model: str = ""
    llm_default_api_key: SecretStr = SecretStr("")
    llm_default_daily_budget: int = Field(default=100, ge=0)
    llm_worker_provider: EnvProvider | None = None
    llm_worker_base_url: str = ""
    llm_worker_model: str = ""
    llm_worker_api_key: SecretStr = SecretStr("")
    llm_worker_daily_budget: int | None = Field(default=None, ge=0)
    llm_regulamento_provider: EnvProvider | None = None
    llm_regulamento_base_url: str = ""
    llm_regulamento_model: str = ""
    llm_regulamento_api_key: SecretStr = SecretStr("")
    llm_regulamento_daily_budget: int | None = Field(default=None, ge=0)
    llm_prefill_provider: EnvProvider | None = None
    llm_prefill_base_url: str = ""
    llm_prefill_model: str = ""
    llm_prefill_api_key: SecretStr = SecretStr("")
    # A visitor spends this one, so it is small and never falls back to the shared budget.
    llm_prefill_daily_budget: int = Field(default=10, ge=0)
    llm_results_provider: EnvProvider | None = None
    llm_results_base_url: str = ""
    llm_results_model: str = ""
    llm_results_api_key: SecretStr = SecretStr("")
    # Off until somebody sets a limit. Only a new kind of list needs a call.
    llm_results_daily_budget: int = Field(default=0, ge=0)
    llm_max_chars: int = 16_000
    llm_regulamento_max_chars: int = 60_000
    # Encrypts the model keys that an admin stores in /ops.
    settings_key: SecretStr = SecretStr("")
    scraper_private_noncommercial: bool = False
    fuzzy_link_threshold: int = 90
    fuzzy_suggest_threshold: int = 80
    page_cap: int = Field(default=20, ge=1)
    detail_page_cap: int = Field(default=60, ge=0)
    body_limit_bytes: int = 2_000_000
    search_provider: Literal["tavily", "brave"] = "tavily"
    search_api_key: SecretStr = SecretStr("")
    search_max_queries_per_day: int = Field(default=20, ge=0, le=100)
    search_max_urls_per_run: int = Field(default=40, ge=0, le=200)
    search_min_confidence: int = Field(default=6, ge=1, le=10)
    seed_demo: bool = False

    def public_origin(self) -> str:
        """Return the scheme and the host of the public address.

        Returns:
            An origin, as a browser writes it.
        """
        parts = urlsplit(self.public_url)
        return f"{parts.scheme}://{parts.netloc}"

    def is_https(self) -> bool:
        """Tell whether browsers use HTTPS. Without it, the cookies cannot be secure.

        Returns:
            True for an https address.
        """
        return urlsplit(self.public_url).scheme == "https"

    def origin_list(self) -> list[str]:
        """Return configured browser origins.

        Returns:
            Origins that may call the API from a browser.
        """
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]


def load_settings() -> Settings:
    """Load settings from the environment.

    Returns:
        The process settings.
    """
    return Settings()


def _need_client_secret(settings: Settings) -> None:
    """Refuse a login, or a service for people, without the secret that proves who asks."""
    if settings.oidc_client_secret.get_secret_value():
        return
    for name, address in (
        ("OIDC_ISSUER", settings.oidc_issuer),
        ("PEOPLE_URL", settings.people_url),
    ):
        if address:
            raise SystemExit(f"{name} needs OIDC_CLIENT_SECRET")


def validate_settings(settings: Settings) -> None:
    """Refuse a login without a secret, an address without HTTPS, and an undocumented public bind.

    Args:
        settings: Settings about to start a process.

    Raises:
        SystemExit: The process must not start.
    """
    address = urlsplit(settings.public_url)
    if address.scheme != "https" and address.hostname not in _LOOPBACK:
        raise SystemExit("PUBLIC_URL must use https unless it is on this machine")
    _need_client_secret(settings)
    if settings.bind_host != "127.0.0.1" and not settings.local_publish:
        raise SystemExit("BIND_HOST other than loopback requires LOCAL_PUBLISH=1")
    try:
        vault(settings.settings_key)
    except ValueError as exc:
        raise SystemExit(str(exc)) from None
