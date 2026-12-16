"""Build the database in one step: apply the migrations, then seed the sample and demo data.

Idempotent, like its two parts. It is the backend's deploy-time build step (change
add-vercel-deployment): the database it writes to ``HS_DATABASE_URL`` is bundled with the
deployment and served read-only. Demo listing dates are relative to the day it runs.

    uv run python -m home_search_api.ingest.build_db
"""

from datetime import date

from alembic import command
from alembic.config import Config

from home_search_api.config import BACKEND_DIR, Settings, get_settings, sqlite_file
from home_search_api.ingest import seed


def migrate(database_url: str, *, configure_logging: bool = True) -> None:
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("sqlalchemy.url", database_url)
    config.attributes["configure_logger"] = configure_logging
    command.upgrade(config, "head")


def main(
    *,
    settings: Settings | None = None,
    today: date | None = None,
    configure_logging: bool = True,
) -> int:
    settings = settings or get_settings()
    path = sqlite_file(settings.database_url)
    print(f"Building database {path or '(non-file URL)'}")
    migrate(settings.database_url, configure_logging=configure_logging)
    return seed.main([], settings=settings, today=today)


if __name__ == "__main__":
    raise SystemExit(main())
