import pytest

from app import config, store


@pytest.fixture
def projects(tmp_path, monkeypatch):
    """Every test gets its own empty projects folder."""
    monkeypatch.setattr(config, "PROJECTS", tmp_path)
    monkeypatch.setattr(store, "PROJECTS", tmp_path)
    return tmp_path
