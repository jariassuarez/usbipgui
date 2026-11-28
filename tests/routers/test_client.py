from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

import services.client_service as client_svc
from errors import CommandTimeoutError, UsbipError, ValidationError
from main import app


def test_load_module_reads_actual_module_state(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(client_svc, "load_module", AsyncMock(return_value=None))
    monkeypatch.setattr(client_svc, "is_module_loaded", lambda: False)

    resp = client.post("/client/module/load")
    assert resp.status_code == 200
    assert "not loaded" in resp.text


def test_list_remote_empty_renders_empty_state_without_error_banner(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(client_svc, "list_remote", AsyncMock(return_value=[]))

    resp = client.get("/client/list", params={"host": "  10.0.0.5  "})
    assert resp.status_code == 200
    assert "No exportable devices found" in resp.text
    assert ">10.0.0.5<" in resp.text
    assert "bg-red-900/40" not in resp.text


def test_attach_error_skips_oob_ports_and_is_not_duplicated(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    err_msg = "Failed to attach 1-3 from 10.0.0.5: device busy"
    list_remote_mock = AsyncMock(return_value=[])
    list_attached_mock = AsyncMock(return_value=[])
    monkeypatch.setattr(client_svc, "attach", AsyncMock(side_effect=UsbipError(err_msg)))
    monkeypatch.setattr(client_svc, "list_remote", list_remote_mock)
    monkeypatch.setattr(client_svc, "list_attached", list_attached_mock)

    resp = client.post("/client/attach", data={"host": "10.0.0.5", "busid": "1-3"})
    assert resp.status_code == 200
    assert resp.text.count(err_msg) == 1
    assert "hx-swap-oob" not in resp.text
    list_remote_mock.assert_awaited_once()
    list_attached_mock.assert_not_awaited()


@pytest.mark.parametrize(
    "exc",
    [
        ValidationError("Invalid remote host: '--evil'"),
        CommandTimeoutError("Command timed out after 30.0s"),
    ],
)
def test_attach_validation_or_timeout_skips_follow_up_calls(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, exc: UsbipError
) -> None:
    list_remote_mock = AsyncMock(return_value=[])
    list_attached_mock = AsyncMock(return_value=[])
    monkeypatch.setattr(client_svc, "attach", AsyncMock(side_effect=exc))
    monkeypatch.setattr(client_svc, "list_remote", list_remote_mock)
    monkeypatch.setattr(client_svc, "list_attached", list_attached_mock)

    resp = client.post("/client/attach", data={"host": "--evil", "busid": "1-3"})
    assert resp.status_code == 200
    assert "hx-swap-oob" not in resp.text
    list_remote_mock.assert_not_awaited()
    list_attached_mock.assert_not_awaited()


def test_attach_surfaces_remote_refresh_error_and_emits_oob_when_attach_succeeds(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(client_svc, "attach", AsyncMock(return_value=None))
    monkeypatch.setattr(
        client_svc,
        "list_remote",
        AsyncMock(side_effect=UsbipError("Cannot reach 10.0.0.5: timeout")),
    )
    monkeypatch.setattr(client_svc, "list_attached", AsyncMock(return_value=[]))

    resp = client.post("/client/attach", data={"host": "10.0.0.5", "busid": "1-3"})
    assert resp.status_code == 200
    assert "Cannot reach 10.0.0.5: timeout" in resp.text
    assert 'id="attached-ports" hx-swap-oob="innerHTML"' in resp.text


def test_attach_does_not_swallow_unexpected_exceptions(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(client_svc, "attach", AsyncMock(return_value=None))
    monkeypatch.setattr(
        client_svc,
        "list_remote",
        AsyncMock(side_effect=RuntimeError("unexpected parser crash")),
    )
    monkeypatch.setattr(client_svc, "list_attached", AsyncMock(return_value=[]))

    no_raise_client = TestClient(app, raise_server_exceptions=True)
    with pytest.raises(RuntimeError, match="unexpected parser crash"):
        no_raise_client.post("/client/attach", data={"host": "10.0.0.5", "busid": "1-3"})


def test_detach_and_list_ports_render_attached_ports(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(client_svc, "detach", AsyncMock(return_value=None))
    monkeypatch.setattr(client_svc, "list_attached", AsyncMock(return_value=[]))

    resp_detach = client.post("/client/detach", data={"port": "0"})
    assert resp_detach.status_code == 200
    assert "No devices currently attached." in resp_detach.text

    resp_ports = client.get("/client/ports")
    assert resp_ports.status_code == 200
    assert "No devices currently attached." in resp_ports.text
