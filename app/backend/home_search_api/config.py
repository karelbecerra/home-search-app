"""Application settings, read from the environment (prefix ``HS_``) and ``.env``."""

from functools import lru_cache
from pathlib import Path
from typing import Annotated, Any

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

# The component root (``app/backend/``). Relative paths in settings resolve against it,
# so commands behave the same whatever the current working directory is.
BACKEND_DIR = Path(__file__).resolve().parent.parent

SQLITE_PREFIX = "sqlite:///"

MIN_API_KEY_LENGTH = 32


def sqlite_file(database_url: str) -> Path | None:
    """The file of a SQLite file URL; None for in-memory or other databases."""
    if database_url.startswith(SQLITE_PREFIX) and database_url != f"{SQLITE_PREFIX}:memory:":
        return Path(database_url.removeprefix(SQLITE_PREFIX))
    return None


class ConfigError(Exception):
    """Invalid serving configuration. Messages name settings, never their values."""


def _split_csv(value: Any) -> Any:
    if isinstance(value, str):
        return [part.strip() for part in value.split(",") if part.strip()]
    return value


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="HS_",
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        hide_input_in_errors=True,  # never echo setting values (keys) in validation errors
    )

    database_url: str = "sqlite:///./home_search.db"
    # Serve the database read-only and immutable (change add-vercel-deployment): for a database
    # built at deploy time on a read-only filesystem. The seed and migrations ignore it.
    database_read_only: bool = False
    # Temporary cross-boundary exception (design D-0): seed data lives in the repo root
    # until the post-MVP refactor moves it into this component.
    sample_path: Path = Path("../../data/sample_listings.json")
    demo_path: Path = Path("../../data/demo_listings.json")

    # Security (change add-listing-search-api, design D-6). Comma-separated lists.
    api_keys: Annotated[list[SecretStr], NoDecode] = []
    enable_docs: bool = False
    cors_origins: Annotated[list[str], NoDecode] = []

    @field_validator("sample_path", "demo_path")
    @classmethod
    def _resolve_against_backend_dir(cls, value: Path) -> Path:
        return value if value.is_absolute() else (BACKEND_DIR / value).resolve()

    @field_validator("database_url")
    @classmethod
    def _resolve_sqlite_path(cls, value: str) -> str:
        path = sqlite_file(value)
        if path is not None and not path.is_absolute():
            return f"{SQLITE_PREFIX}{(BACKEND_DIR / path).resolve()}"
        return value

    @field_validator("api_keys", "cors_origins", mode="before")
    @classmethod
    def _parse_comma_separated(cls, value: Any) -> Any:
        return _split_csv(value)


def check_serving_config(settings: Settings) -> None:
    """Refuse to serve the API with an unsafe configuration.

    Called by the app factory, so the seed and migrations do not need an API key.
    """
    if not settings.api_keys:
        raise ConfigError(
            "HS_API_KEYS is not set: configure at least one API key (generate one with "
            "`make secret`)."
        )
    if any(len(key.get_secret_value()) < MIN_API_KEY_LENGTH for key in settings.api_keys):
        raise ConfigError(
            f"HS_API_KEYS contains a key shorter than {MIN_API_KEY_LENGTH} characters "
            "(generate one with `make secret`)."
        )
    if any(origin == "*" for origin in settings.cors_origins):
        raise ConfigError("HS_CORS_ORIGINS must list explicit origins; '*' is not allowed.")
    if settings.database_read_only:
        path = sqlite_file(settings.database_url)
        if path is not None and not path.is_file():
            raise ConfigError(
                f"HS_DATABASE_READ_ONLY is set but the database file {path} does not exist "
                "(build it with `make build-db`)."
            )


@lru_cache
def get_settings() -> Settings:
    return Settings()
