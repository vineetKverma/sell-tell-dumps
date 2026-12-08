"""Unit tests for POST /api/sessions endpoint error handling and session creation."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

# Ensure current worktree root is prioritized
_WORKTREE_ROOT = Path(__file__).resolve().parents[1]
if str(_WORKTREE_ROOT) not in sys.path:
    sys.path.insert(0, str(_WORKTREE_ROOT))


@pytest.fixture(scope="module")
def app_module():
    """Fixture mocking GCP authentication and session service without persistent monkeypatch or environment leakage across test suites."""
    mock_creds = mock.MagicMock()
    env_patch = {
        "VERTEX_AI_AGENT_ENGINE_ID": "dummy-agent-engine-id",
        "GOOGLE_CLOUD_PROJECT": "dummy-project",
        "BQ_ANALYTICS_ENABLED": "false",
    }
    with mock.patch.dict(os.environ, env_patch):
        with mock.patch("google.auth.default", return_value=(mock_creds, "dummy-project")):
            import app.main as main_mod
            yield main_mod


@pytest.fixture
def mock_session_service(app_module):
    """Mock session_service.create_session on app.main as an AsyncMock."""
    with mock.patch.object(
        app_module.session_service, "create_session", new_callable=mock.AsyncMock
    ) as m:
        yield m


@pytest.mark.asyncio
async def test_create_session_endpoint_raises_503_on_failure(app_module, mock_session_service):
    """When session_service.create_session raises, endpoint raises HTTPException 503.

    Verifies:
    1. HTTP 503 status code is returned.
    2. Detail is generic: 'Failed to create session'.
    3. Internal exception details / sensitive strings are NOT exposed.
    """
    sensitive_err_msg = (
        "Internal Vertex AI failure: Agent Engine backend timeout at 10.240.0.5:443; "
        "internal_token=secret_internal_token_xyz"
    )
    mock_session_service.side_effect = RuntimeError(sensitive_err_msg)

    payload = app_module.CreateSessionRequest(
        user_id="test_user",
        planned_topics=["Pricing discussion"],
        campaign_type="standard_sales",
    )

    with pytest.raises(HTTPException) as exc_info:
        await app_module.create_session_endpoint(payload)

    exc = exc_info.value
    assert exc.status_code == 503
    assert exc.detail == "Failed to create session"
    assert "Internal Vertex AI failure" not in str(exc.detail)
    assert "secret_internal_token_xyz" not in str(exc.detail)
    assert "10.240.0.5" not in str(exc.detail)


def test_create_session_endpoint_http_503_via_client(app_module, mock_session_service):
    """When session_service.create_session raises, HTTP client receives 503 Service Unavailable."""
    sensitive_err_msg = "Vertex connection error: secret_key_12345 leaked"
    mock_session_service.side_effect = Exception(sensitive_err_msg)

    # Use TestClient directly without entering context manager to avoid triggering lifespan/background workers
    client = TestClient(app_module.app, raise_server_exceptions=False)
    response = client.post(
        "/api/sessions",
        json={"user_id": "test_user", "planned_topics": ["Pricing"]},
    )

    assert response.status_code == 503
    assert response.json() == {"detail": "Failed to create session"}
    assert "secret_key_12345" not in response.text


@pytest.mark.asyncio
async def test_create_session_endpoint_success(app_module, mock_session_service):
    """When session_service.create_session succeeds, returns status ok with minted session ID."""
    fake_session = SimpleNamespace(id="server-minted-session-789", user_id="test_user")
    mock_session_service.return_value = fake_session

    payload = app_module.CreateSessionRequest(
        user_id="test_user",
        planned_topics=["Pricing discussion"],
        campaign_type="standard_sales",
    )

    result = await app_module.create_session_endpoint(payload)

    assert result == {
        "status": "ok",
        "session_id": "server-minted-session-789",
        "user_id": "test_user",
    }
