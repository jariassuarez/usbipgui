from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

import services.client_service as client_svc
import services.server_service as server_svc
from errors import UsbipError
from models.server import DaemonStatus, LocalDevice


def test_health_endpoint(client: TestClient) -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_index_page(client: TestClient) -> None:
    resp = client.get("/")
    assert resp.status_code == 200
    assert "USB/IP Web Interface" in resp.text


def test_server_page_does_not_double_fetch_on_load(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        server_svc,
        "get_status",
        AsyncMock(return_value=DaemonStatus(host_module_loaded=True, is_running=True, pid=123)),
    )
    monkeypatch.setattr(server_svc, "list_devices", AsyncMock(return_value=[]))

    resp = client.get("/server")
    assert resp.status_code == 200
    assert "pid 123" in resp.text
    # SSR already loaded daemon status and device list; must not re-fetch via hx-trigger="load"
    assert 'hx-trigger="load"' not in resp.text


def test_server_page_lists_devices_even_when_host_module_not_loaded(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    devices = [
        LocalDevice(
            busid="1-3",
            vendor_id="0461",
            product_id="4e22",
            vendor_name="Primax",
            product_name="Dell Mouse",
        )
    ]
    monkeypatch.setattr(
        server_svc,
        "get_status",
        AsyncMock(return_value=DaemonStatus(host_module_loaded=False, is_running=False)),
    )
    monkeypatch.setattr(server_svc, "list_devices", AsyncMock(return_value=devices))

    resp = client.get("/server")
    assert resp.status_code == 200
    assert "Dell Mouse" in resp.text


def test_client_page_does_not_double_fetch_on_load(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(client_svc, "is_module_loaded", lambda: True)
    monkeypatch.setattr(client_svc, "list_attached", AsyncMock(return_value=[]))

    resp = client.get("/client")
    assert resp.status_code == 200
    assert "loaded" in resp.text
    assert 'hx-trigger="load"' not in resp.text


def test_server_page_preserves_status_and_renders_error_once_when_devices_fail(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    err_msg = "Failed to list USB devices: permission denied"
    monkeypatch.setattr(
        server_svc,
        "get_status",
        AsyncMock(return_value=DaemonStatus(host_module_loaded=True, is_running=True, pid=123)),
    )
    monkeypatch.setattr(server_svc, "list_devices", AsyncMock(side_effect=UsbipError(err_msg)))

    resp = client.get("/server")
    assert resp.status_code == 200
    assert "pid 123" in resp.text
    assert resp.text.count(err_msg) == 1


def test_client_page_preserves_module_state_and_renders_error_once_when_ports_fail(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    err_msg = "Failed to list attached ports: vhci error"
    monkeypatch.setattr(client_svc, "is_module_loaded", lambda: True)
    monkeypatch.setattr(client_svc, "list_attached", AsyncMock(side_effect=UsbipError(err_msg)))

    resp = client.get("/client")
    assert resp.status_code == 200
    assert "Load Module" not in resp.text
    assert resp.text.count(err_msg) == 1
