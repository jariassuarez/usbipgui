import asyncio

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, JSONResponse

import services.client_service as client_svc
import services.server_service as server_svc
from routers._helpers import try_usbip
from templating import templates

router = APIRouter()


@router.get("/health", response_class=JSONResponse)
async def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/", response_class=HTMLResponse)
async def index(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(request=request, name="index.html")


@router.get("/server", response_class=HTMLResponse)
async def server_page(request: Request) -> HTMLResponse:
    (status, status_error), (devices, devices_error) = await asyncio.gather(
        try_usbip(server_svc.get_status(), None),
        try_usbip(server_svc.list_devices(), []),
    )
    return templates.TemplateResponse(
        request=request,
        name="server/page.html",
        context={
            "status": status,
            "status_error": status_error,
            "devices": devices,
            "devices_error": devices_error,
        },
    )


@router.get("/client", response_class=HTMLResponse)
async def client_page(request: Request) -> HTMLResponse:
    module_loaded = client_svc.is_module_loaded()
    if module_loaded:
        attached, ports_error = await try_usbip(client_svc.list_attached(), [])
    else:
        attached, ports_error = [], None
    return templates.TemplateResponse(
        request=request,
        name="client/page.html",
        context={
            "module_loaded": module_loaded,
            "attached": attached,
            "ports_error": ports_error,
        },
    )
