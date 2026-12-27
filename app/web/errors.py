"""Pesan kesalahan: JSON untuk API, halaman biasa untuk peramban."""
from fastapi import FastAPI, Request
from fastapi.exception_handlers import http_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, RedirectResponse
from starlette.exceptions import HTTPException

from ..api.deps import PasswordChangeNeeded
from .render import page

TITLES = {403: "Tidak diizinkan", 404: "Tidak ditemukan", 410: "Sudah berakhir"}


async def _http_error(request: Request, error: HTTPException):
    if request.url.path.startswith(("/api/", "/static/")):
        return await http_exception_handler(request, error)
    if error.status_code == 401:
        return RedirectResponse("/masuk", 303)
    if isinstance(error, PasswordChangeNeeded):
        return RedirectResponse("/akun", 303)
    missing = "Halaman ini tidak ada, atau bukan milik rumah sakit Anda."
    message = error.detail if error.status_code in (403, 410) else missing
    return page(request, "galat", None, error.status_code, title=TITLES.get(error.status_code, "Gagal"), message=message)


async def _invalid(request: Request, error: RequestValidationError):
    """Sebutkan isian yang salah saja. Nilainya tidak dikirim balik karena bisa berupa kata sandi."""
    if not request.url.path.startswith("/api/"):
        return await _http_error(request, HTTPException(404))
    fields = sorted({str(e["loc"][-1]) for e in error.errors()})
    return JSONResponse({"detail": "Ada isian yang belum benar.", "fields": fields}, 422)


def install(app: FastAPI) -> None:
    app.add_exception_handler(HTTPException, _http_error)
    app.add_exception_handler(RequestValidationError, _invalid)
