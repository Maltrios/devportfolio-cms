import os
import subprocess
import sys

from tests.conftest import SERVER_DIR


def alembic(*args):
    return subprocess.run(
        [sys.executable, "-m", "alembic", *args],
        cwd=SERVER_DIR, env=os.environ.copy(), capture_output=True, text=True,
    )


def test_models_match_migrations():
    result = alembic("check")

    assert result.returncode == 0, result.stdout + result.stderr


def test_database_is_at_the_latest_migration():
    heads = alembic("heads").stdout.split()[0]
    current = alembic("current").stdout

    assert heads in current
