import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

SERVER_DIR = Path(__file__).resolve().parent.parent


def _resolve_test_database_url():
    explicit = os.getenv("TEST_DATABASE_URL")
    base = explicit or os.getenv("DATABASE_URL")

    if not base:
        pytest.exit(
            "Brak DATABASE_URL (ani TEST_DATABASE_URL). Uruchom testy w "
            "kontenerze: docker compose exec server pytest",
            returncode=2,
        )

    url = make_url(base)

    if not explicit:
        url = url.set(database=f"{url.database}_test")

    if not re.fullmatch(r"[A-Za-z0-9_]+_test", url.database or ""):
        pytest.exit(
            f"ODMOWA: baza '{url.database}' nie wygląda na testową (nazwa "
            "musi kończyć się na _test). Testy nie ruszą tej bazy.",
            returncode=2,
        )

    return url


TEST_URL = _resolve_test_database_url()
UPLOAD_ROOT = tempfile.mkdtemp(prefix="portfolio-test-uploads-")

os.environ["DATABASE_URL"] = TEST_URL.render_as_string(hide_password=False)
os.environ["UPLOAD_DIR"] = UPLOAD_ROOT
os.environ["COOKIE_SECURE"] = "false"


def _create_database_if_missing(url):
    admin_engine = create_engine(
        url.set(database="postgres"), isolation_level="AUTOCOMMIT"
    )
    with admin_engine.connect() as connection:
        exists = connection.execute(
            text("SELECT 1 FROM pg_database WHERE datname = :name"),
            {"name": url.database},
        ).scalar()
        if not exists:
            connection.execute(text(f'CREATE DATABASE "{url.database}"'))
    admin_engine.dispose()


@pytest.fixture(scope="session", autouse=True)
def database():
    _create_database_if_missing(TEST_URL)

    engine = create_engine(TEST_URL)
    with engine.begin() as connection:
        connection.execute(text("DROP SCHEMA public CASCADE"))
        connection.execute(text("CREATE SCHEMA public"))
    engine.dispose()

    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=SERVER_DIR,
        env=os.environ.copy(),
        check=True,
    )
    yield


@pytest.fixture(autouse=True)
def clean_state(database):
    from database import Base, engine
    import models

    names = ", ".join(f'"{table.name}"' for table in Base.metadata.sorted_tables)
    with engine.begin() as connection:
        connection.execute(text(f"TRUNCATE TABLE {names} RESTART IDENTITY CASCADE"))

    for sub in ("projects", "profile"):
        folder = Path(UPLOAD_ROOT) / sub
        if folder.exists():
            for item in folder.iterdir():
                if item.is_file():
                    item.unlink()
    yield


@pytest.fixture
def db():
    from database import SessionLocal

    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def app():
    from main import app as fastapi_app

    return fastapi_app


@pytest.fixture
def client(app):
    from fastapi.testclient import TestClient

    return TestClient(app)


@pytest.fixture
def admin_user(db):
    from models.admin import AdminUser
    from tests.helpers import ADMIN_EMAIL, ADMIN_USERNAME, PASSWORD_HASH

    user = AdminUser(
        username=ADMIN_USERNAME, email=ADMIN_EMAIL, password_hash=PASSWORD_HASH
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture
def admin_client(app, db, admin_user):
    from fastapi.testclient import TestClient
    from models.admin import AdminSession
    from services.sessions import create_session_token, hash_session_token

    token = create_session_token()
    db.add(
        AdminSession(
            admin_user_id=admin_user.id,
            token_hash=hash_session_token(token),
            expires_at=datetime.now(timezone.utc) + timedelta(days=1),
        )
    )
    db.commit()

    return TestClient(app, headers={"Cookie": f"admin_session={token}"})


@pytest.fixture
def uploads():
    def files_in(subdir: str) -> list[str]:
        folder = Path(UPLOAD_ROOT) / subdir
        return sorted(p.name for p in folder.glob("*"))

    return files_in
