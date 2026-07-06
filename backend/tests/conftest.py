from collections.abc import Iterator

import pytest


@pytest.fixture(autouse=True)
def isolated_database(tmp_path, monkeypatch) -> Iterator[None]:
    monkeypatch.setenv("PM_DB_PATH", str(tmp_path / "pm.sqlite3"))
    yield
