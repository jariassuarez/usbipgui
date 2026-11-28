import asyncio

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse

import services.client_service as svc
from errors import CommandTimeoutError, UsbipError
from routers._helpers import try_usbip
from templating import templates
from validators import ValidationError

router = APIRouter(prefix="/client")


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
    devices, error = await try_usbip(svc.list_remote(host), [])
    return templates.TemplateResponse(
        request=request,
        name="client/_remote_devices.html",
        context={"host": host, "devices": devices, "error": error},
    )


@router.post("/attach", response_class=HTMLResponse)
async def attach(
    request: Request,
    host: str = Form(...),
    busid: str = Form(...),
) -> HTMLResponse:
    try:
        await svc.attach(host, busid)
    except (ValidationError, CommandTimeoutError) as exc:
        return templates.TemplateResponse(
            request=request,
            name="client/_remote_devices.html",
            context={"host": host, "devices": [], "error": str(exc)},
        )
    except UsbipError as exc:
        devices, _ = await try_usbip(svc.list_remote(host), [])
        return templates.TemplateResponse(
            request=request,
            name="client/_remote_devices.html",
            context={"host": host, "devices": devices, "error": str(exc)},
        )

    (devices, remote_error), (attached, ports_error) = await asyncio.gather(
        try_usbip(svc.list_remote(host), []),
        try_usbip(svc.list_attached(), []),
    )
    return templates.TemplateResponse(
        request=request,
        name="client/_attach_result.html",
        context={
            "host": host,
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
    return templates.TemplateResponse(
        request=request,
        name="client/_attached_ports.html",
        context={"attached": attached, "error": error or list_error},
    )


@router.get("/ports", response_class=HTMLResponse)
async def list_ports(request: Request) -> HTMLResponse:
    attached, error = await try_usbip(svc.list_attached(), [])
    return templates.TemplateResponse(
        request=request,
        name="client/_attached_ports.html",
        context={"attached": attached, "error": error},
    )
