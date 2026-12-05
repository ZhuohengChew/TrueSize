"""Tests run against a temp data folder, never the real one. They are light: no GPU, no network."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


@pytest.fixture(autouse=True)
def no_framing_model(monkeypatch):
    """The cut-out model is off in tests; framing tests feed boxes in or turn it on themselves."""
    from app import config
    monkeypatch.setattr(config, "FRAMING", "off")


@pytest.fixture(autouse=True)
def mock_agents(monkeypatch):
    """Tests never call OpenAI, even when api/.env is set to live mode with a real key (a live .env made
    the suite send real GPT calls). Tests that need GPT answers fake them themselves."""
    from app import config
    monkeypatch.setattr(config, "AGENT_MODE", "mock")
    monkeypatch.setattr(config, "OPENAI_API_KEY", "")


@pytest.fixture()
def client(tmp_path, monkeypatch):
    from app import config, db
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    monkeypatch.setattr(config, "FILES_DIR", tmp_path / "files")
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setattr(config, "PUBLIC_URL_FILE", tmp_path / "public_url.txt")
    db.reset_engine()
    db.init_db()
    from fastapi.testclient import TestClient
    from app.main import app
    with TestClient(app) as c:
        yield c
    db.reset_engine()


@pytest.fixture()
def box_glb(tmp_path):
    """Make a box model with given extents (x, y, z) in arbitrary units, off-centre like raw AI output."""
    import trimesh

    def make(x, y, z, name="raw.glb"):
        m = trimesh.creation.box(extents=(x, y, z))
        m.apply_translation((0.3, -0.2, 0.1))
        p = tmp_path / name
        m.export(p)
        return p
    return make
