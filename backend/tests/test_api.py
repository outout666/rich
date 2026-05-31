from collections.abc import Generator
from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

from app.db import models  # noqa: F401
from app.db.session import get_session
from app.main import create_app


TEST_TRADE_DATE = date(2026, 5, 29)


@pytest.fixture()
def api_client() -> Generator[TestClient, None, None]:
    # 每个 API 测试使用独立内存库，避免污染真实 assistant.db。
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    app = create_app(run_startup_init=False)
    original_get_session_override = app.dependency_overrides.get(get_session)

    def override_session() -> Generator[Session, None, None]:
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = override_session
    try:
        with TestClient(app) as client:
            yield client
    finally:
        # 只恢复本 fixture 改动的 get_session 覆盖，保留其他测试可能设置的覆盖项。
        if original_get_session_override is None:
            app.dependency_overrides.pop(get_session, None)
        else:
            app.dependency_overrides[get_session] = original_get_session_override


def test_test_client_context_can_skip_startup_db_init(monkeypatch) -> None:
    def fail_init_db() -> None:
        raise AssertionError("init_db should not run in isolated API tests")

    import app.main as main

    monkeypatch.setattr(main, "init_db", fail_init_db)
    app = create_app(run_startup_init=False)

    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200


def test_health_returns_ok(api_client: TestClient) -> None:
    response = api_client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_latest_analysis_returns_empty_state(api_client: TestClient) -> None:
    response = api_client.get("/api/analysis/latest")

    assert response.status_code == 200
    assert response.json() == {"analysis": None, "sectors": [], "stocks": []}


def test_run_analysis_then_read_latest_analysis(api_client: TestClient) -> None:
    run_response = api_client.post(
        f"/api/analysis/run?trade_date={TEST_TRADE_DATE.isoformat()}"
    )
    latest_response = api_client.get("/api/analysis/latest")

    assert run_response.status_code == 200
    analysis_run_id = run_response.json()["analysis_run_id"]
    assert analysis_run_id is not None

    assert latest_response.status_code == 200
    payload = latest_response.json()
    assert payload["analysis"]["id"] == analysis_run_id
    assert payload["analysis"]["trade_date"] == TEST_TRADE_DATE.isoformat()
    assert len(payload["sectors"]) == 3
    assert len(payload["stocks"]) == 5


def test_tracking_detail_returns_404_for_missing_batch(
    api_client: TestClient,
) -> None:
    response = api_client.get("/api/tracking/999")

    assert response.status_code == 404
    assert response.json() == {"detail": "跟踪批次不存在。"}


def test_tracking_detail_returns_batch_rows_and_suggestions(
    api_client: TestClient,
) -> None:
    run_response = api_client.post(
        f"/api/analysis/run?trade_date={TEST_TRADE_DATE.isoformat()}"
    )
    analysis_run_id = run_response.json()["analysis_run_id"]
    batches_response = api_client.get("/api/tracking")
    batch = batches_response.json()["batches"][0]

    update_response = api_client.post(
        f"/api/tracking/{batch['id']}/update?trade_date=2026-06-01"
    )
    detail_response = api_client.get(f"/api/tracking/{batch['id']}")

    assert update_response.status_code == 200
    assert detail_response.status_code == 200
    payload = detail_response.json()
    assert payload["batch"]["analysis_run_id"] == analysis_run_id
    assert payload["batch"]["start_date"] == TEST_TRADE_DATE.isoformat()
    assert len(payload["rows"]) == 5
    assert payload["rows"][0]["batch_id"] == batch["id"]
    assert payload["suggestions"] == []
