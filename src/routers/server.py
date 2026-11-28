from collections.abc import Awaitable

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

import services.server_service as svc
from config import settings
from models.server import DaemonStatus, LocalDevice
from routers._helpers import try_usbip
from templating import templates

router = APIRouter(prefix="/server")


def _render_daemon_status(
    request: Request,
    status: DaemonStatus | None,
    error: str | None,
) -> HTMLResponse:
    return templates.TemplateResponse(
        request=request,
        name="server/_daemon_status.html",
        context={"status": status, "error": error},
    )


def _render_device_list(
    request: Request,
    devices: list[LocalDevice],
    error: str | None,
) -> HTMLResponse:
    return templates.TemplateResponse(
        request=request,
        name="server/_device_list.html",
        context={"devices": devices, "error": error},
    )


async def _mutate_daemon_and_render(
    request: Request,
    action: Awaitable[DaemonStatus],
) -> HTMLResponse:
    status, error = await try_usbip(action, None)
    if error is not None:
        status, _ = await try_usbip(svc.get_status(), None)
    return _render_daemon_status(request, status, error)


async def _mutate_device_and_render(
    request: Request,
    action: Awaitable[None],
) -> HTMLResponse:
    _, error = await try_usbip(action, None)
    devices, list_error = await try_usbip(svc.list_devices(), [])
    return _render_device_list(request, devices, error or list_error)


@router.get("/status", response_class=HTMLResponse)
async def get_status(request: Request) -> HTMLResponse:
    status, error = await try_usbip(svc.get_status(), None)
    return _render_daemon_status(request, status, error)


@router.post("/daemon/start", response_class=HTMLResponse)
async def start_daemon(request: Request) -> HTMLResponse:
    return await _mutate_daemon_and_render(request, svc.start(usbip_port=settings.usbip_port))


@router.post("/daemon/stop", response_class=HTMLResponse)
async def stop_daemon(request: Request) -> HTMLResponse:
    return await _mutate_daemon_and_render(request, svc.stop())


@router.get("/devices", response_class=HTMLResponse)
async def list_devices(request: Request) -> HTMLResponse:
    devices, error = await try_usbip(svc.list_devices(), [])
    return _render_device_list(request, devices, error)


@router.post("/devices/{busid}/bind", response_class=HTMLResponse)
async def bind_device(busid: str, request: Request) -> HTMLResponse:
    return await _mutate_device_and_render(request, svc.bind(busid))


@router.post("/devices/{busid}/unbind", response_class=HTMLResponse)
async def unbind_device(busid: str, request: Request) -> HTMLResponse:
    return await _mutate_device_and_render(request, svc.unbind(busid))
