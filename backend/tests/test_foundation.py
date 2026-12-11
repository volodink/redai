import pytest
from fastapi.testclient import TestClient

from redai.auth import DevGate
from redai.main import create_app
from redai.settings import Settings

TOKEN = "test-only-" + "x" * 40


@pytest.mark.parametrize("auth", [None, "Basic abc", "Bearer wrong", "Bearer"])
def test_gate_rejects_bad_credentials(auth: str | None) -> None:
    assert not DevGate(TOKEN, True).permits(auth)


def test_gate_requires_opt_in_and_strong_token() -> None:
    assert not DevGate(TOKEN, False).permits(f"Bearer {TOKEN}")
    assert not DevGate("weak", True).permits("Bearer weak")
    assert DevGate(TOKEN, True).permits(f"Bearer {TOKEN}")


def test_default_deny_and_readiness() -> None:
    with TestClient(create_app(Settings())) as client:
        assert client.get("/api/v1/health/live").json() == {"status": "ok"}
        assert client.get("/api/v1/health/ready").status_code == 503
        assert client.get("/api/v1/foundation").status_code == 401
        assert client.post("/mcp", json={}).status_code == 401


def test_rest_and_mcp_share_metadata() -> None:
    config = Settings(gate=DevGate(TOKEN, True))
    headers = {
        "Authorization": f"Bearer {TOKEN}",
        "Accept": "application/json, text/event-stream",
    }
    with TestClient(create_app(config)) as client:
        info = client.get("/api/v1/foundation", headers=headers)
        assert info.status_code == 200
        assert info.json()["product_data_available"] is False
        initialize = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2025-03-26",
                "capabilities": {},
                "clientInfo": {"name": "foundation-test", "version": "0.1"},
            },
        }
        result = client.post("/mcp", headers=headers, json=initialize)
        assert result.status_code == 200
        assert result.json()["result"]["serverInfo"]["name"] == "RedAI Foundation"
        headers["MCP-Protocol-Version"] = result.json()["result"]["protocolVersion"]
        result = client.post(
            "/mcp", headers=headers,
            json={"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        )
        assert result.status_code == 200
        assert [t["name"] for t in result.json()["result"]["tools"]] == ["get_foundation_info"]
        result = client.post(
            "/mcp", headers=headers,
            json={
                "jsonrpc": "2.0", "id": 3, "method": "tools/call",
                "params": {"name": "get_foundation_info", "arguments": {}},
            },
        )
        assert result.status_code == 200
        assert result.json()["result"].get("isError", False) is False
        assert client.post(
            "/mcp", headers={**headers, "Origin": "https://evil.example"}, json=initialize
        ).status_code in (400, 403)
