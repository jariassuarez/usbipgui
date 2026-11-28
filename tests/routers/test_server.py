from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

import services.server_service as server_svc
from errors import UsbipError
from models.server import DaemonStatus, LocalDevice


def test_status_and_devices_endpoints_render_fragments(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        server_svc,
        "get_status",
        AsyncMock(return_value=DaemonStatus(host_module_loaded=True, is_running=True, pid=77)),
    )
    monkeypatch.setattr(server_svc, "list_devices", AsyncMock(return_value=[]))

    resp_status = client.get("/server/status")
    assert resp_status.status_code == 200
    assert "pid 77" in resp_status.text

    resp_devices = client.get("/server/devices")
    assert resp_devices.status_code == 200
    assert "No USB devices found." in resp_devices.text


def test_daemon_start_surfaces_error_instead_of_swallowing(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        server_svc,
        "start",
        AsyncMock(side_effect=UsbipError("Failed to load usbip_host module: denied")),
    )
    monkeypatch.setattr(
        server_svc,
        "get_status",
        AsyncMock(return_value=DaemonStatus(host_module_loaded=False, is_running=False)),
    )

    resp = client.post("/server/daemon/start", follow_redirects=False)
    assert resp.status_code == 200
    assert "Failed to load usbip_host module: denied" in resp.text


def test_daemon_stop_surfaces_error_instead_of_swallowing(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        server_svc,
        "stop",
        AsyncMock(side_effect=UsbipError("Failed to stop usbipd: perm denied")),
    )
    monkeypatch.setattr(
        server_svc,
        "get_status",
        AsyncMock(return_value=DaemonStatus(host_module_loaded=True, is_running=True, pid=55)),
    )

    resp = client.post("/server/daemon/stop", follow_redirects=False)
    assert resp.status_code == 200
    assert "Failed to stop usbipd: perm denied" in resp.text


def test_bind_and_unbind_render_safe_row_id_and_handle_validation_error(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    devices = [
        LocalDevice(
            busid="1-2.4",
            vendor_id="046d",
            product_id="c52b",
            vendor_name="Logitech",
            product_name="Receiver",
            is_exported=True,
        )
    ]
    monkeypatch.setattr(server_svc, "bind", AsyncMock(return_value=None))
    monkeypatch.setattr(server_svc, "unbind", AsyncMock(return_value=None))
    monkeypatch.setattr(server_svc, "list_devices", AsyncMock(return_value=devices))

    resp = client.post("/server/devices/1-2.4/bind")
    assert resp.status_code == 200
    assert 'id="device-row-1-2-4"' in resp.text

    resp_unbind = client.post("/server/devices/1-2.4/unbind")
    assert resp_unbind.status_code == 200
    assert 'id="device-row-1-2-4"' in resp_unbind.text

    # Exercise real server_svc.bind validation without mocking bind()
    monkeypatch.undo()
    monkeypatch.setattr(server_svc, "list_devices", AsyncMock(return_value=devices))
    resp_err = client.post("/server/devices/--bad/bind")
    assert resp_err.status_code == 200
    assert "Invalid USB bus ID" in resp_err.text

    # Slash-containing path segments must not match a USB busid route
    resp_slash = client.post("/server/devices/foo/bar/bind")
    assert resp_slash.status_code == 404
