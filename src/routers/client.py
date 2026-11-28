import asyncio

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse

import services.client_service as svc
from errors import CommandTimeoutError, UsbipError, ValidationError
from models.client import AttachedPort, RemoteDevice
from routers._helpers import try_usbip
from templating import templates

router = APIRouter(prefix="/client")


def _render_remote_devices(
    request: Request,
    host: str,
    devices: list[RemoteDevice],
    error: str | None,
) -> HTMLResponse:
    return templates.TemplateResponse(
        request=request,
        name="client/_remote_devices.html",
        context={"host": host, "devices": devices, "error": error},
    )


def _render_attached_ports(
    request: Request,
    attached: list[AttachedPort],
    error: str | None,
) -> HTMLResponse:
    return templates.TemplateResponse(
        request=request,
        name="client/_attached_ports.html",
        context={"attached": attached, "error": error},
    )


@router.post("/module/load", response_class=HTMLResponse)
async def load_module(request: Request) -> HTMLResponse:
    _, error = await try_usbip(svc.load_module(), None)
    return templates.TemplateResponse(
        request=request,
        name="client/_vhci_status.html",
        context={"module_loaded": svc.is_module_loaded(), "error": error},
    )


@router.get("/list", response_class=HTMLResponse)
async def list_remote(request: Request, host: str) -> HTMLResponse:
    clean_host = host.strip()
    devices, error = await try_usbip(svc.list_remote(clean_host), [])
    return _render_remote_devices(request, clean_host, devices, error)


@router.post("/attach", response_class=HTMLResponse)
async def attach(
    request: Request,
    host: str = Form(...),
    busid: str = Form(...),
) -> HTMLResponse:
    clean_host = host.strip()
    try:
        await svc.attach(clean_host, busid)
    except UsbipError as exc:
        devices = (
            []
            if isinstance(exc, (ValidationError, CommandTimeoutError))
            else (await try_usbip(svc.list_remote(clean_host), []))[0]
        )
        return _render_remote_devices(request, clean_host, devices, str(exc))

    (devices, remote_error), (attached, ports_error) = await asyncio.gather(
        try_usbip(svc.list_remote(clean_host), []),
        try_usbip(svc.list_attached(), []),
    )
    return templates.TemplateResponse(
        request=request,
        name="client/_attach_result.html",
        context={
            "host": clean_host,
            "devices": devices,
            "attached": attached,
            "error": remote_error,
            "ports_error": ports_error,
        },
    )


@router.post("/detach", response_class=HTMLResponse)
async def detach(request: Request, port: int = Form(...)) -> HTMLResponse:
    _, error = await try_usbip(svc.detach(port), None)
    attached, list_error = await try_usbip(svc.list_attached(), [])
    return _render_attached_ports(request, attached, error or list_error)


@router.get("/ports", response_class=HTMLResponse)
async def list_ports(request: Request) -> HTMLResponse:
    attached, error = await try_usbip(svc.list_attached(), [])
    return _render_attached_ports(request, attached, error)
