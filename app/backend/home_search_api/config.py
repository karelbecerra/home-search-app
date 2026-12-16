"""Application settings, read from the environment (prefix ``HS_``) and ``.env``."""

from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# The component root (``app/backend/``). Relative paths in settings resolve against it,
# so commands behave the same whatever the current working directory is.
BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="HS_",
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = "sqlite:///./home_search.db"
    # Temporary cross-boundary exception (design D-0): seed data lives in the repo root
    # until the post-MVP refactor moves it into this component.
    sample_path: Path = Path("../../sample_listings.json")
    demo_path: Path = Path("../../data/demo_listings.json")

    @field_validator("sample_path", "demo_path")
    @classmethod
    def _resolve_against_backend_dir(cls, value: Path) -> Path:
        return value if value.is_absolute() else (BACKEND_DIR / value).resolve()

    @field_validator("database_url")
    @classmethod
    def _resolve_sqlite_path(cls, value: str) -> str:
        prefix = "sqlite:///"
        if value.startswith(prefix) and value != f"{prefix}:memory:":
            path = Path(value.removeprefix(prefix))
            if not path.is_absolute():
                return f"{prefix}{(BACKEND_DIR / path).resolve()}"
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
