"""Test fixtures — an isolated SQLite DB and a TestClient per test.

The app uses a module-level engine/session factory and reads DB rows through
get_db (whose globals are resolved at call time). We point engine + SessionLocal at
a fresh temp-file DB per test and redirect PDF output into the temp dir, so tests
are fully isolated without reloading model classes.
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("SESSION_SECRET", "test-secret")
    monkeypatch.setenv("SEED_PW_ANDREW", "andrew-pw")

    import app.db as db

    # Point the shared engine/session factory at an isolated temp DB.
    test_engine = create_engine(
        f"sqlite:///{tmp_path / 'test.db'}",
        connect_args={"check_same_thread": False},
    )
    monkeypatch.setattr(db, "engine", test_engine)
    monkeypatch.setattr(
        db, "SessionLocal", sessionmaker(bind=test_engine, autoflush=False, autocommit=False)
    )

    # Redirect PDF output into the temp dir (render.py captured PDF_DIR at import).
    import app.config as config
    import app.pdf.render as render

    pdf_dir = tmp_path / "pdfs"
    monkeypatch.setattr(config, "PDF_DIR", pdf_dir)
    monkeypatch.setattr(render, "PDF_DIR", pdf_dir)

    import app.main as main

    # Entering the context runs the lifespan: init_db() + seed against test_engine.
    with TestClient(main.app) as test_client:
        yield test_client


def login(test_client: TestClient) -> None:
    resp = test_client.post(
        "/login",
        data={"email": "andrew@windbrook.example", "password": "andrew-pw"},
        follow_redirects=False,
    )
    assert resp.status_code == 303
