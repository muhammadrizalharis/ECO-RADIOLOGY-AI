"""Pemeriksaan yang berlaku untuk semua permintaan."""
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware

MAX_BODY = 32 * 1024
HEADERS = {
    "Content-Security-Policy": "default-src 'self'; img-src 'self' data:; frame-ancestors 'none'; "
                               "base-uri 'none'; form-action 'self'; object-src 'none'",
    "Cross-Origin-Opener-Policy": "same-origin",
    "Cross-Origin-Resource-Policy": "same-origin",
    "Referrer-Policy": "no-referrer",
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
}


def _refusal(request: Request) -> JSONResponse | None:
    if request.method in {"GET", "HEAD", "OPTIONS"}:
        return None
    # Situs lain tidak bisa menambahkan header ini tanpa izin CORS, dan CORS tidak dibuka.
    if request.headers.get("x-requested-with") != "eco":
        return JSONResponse({"detail": "Permintaan ditolak."}, 403)
    length = request.headers.get("content-length", "")
    if not length.isdecimal():
        return JSONResponse({"detail": "Ukuran permintaan tidak diketahui."}, 411)
    if int(length) > MAX_BODY:
        return JSONResponse({"detail": "Permintaan terlalu besar."}, 413)
    return None


def install(app: FastAPI, allowed_hosts: tuple[str, ...]) -> None:
    @app.middleware("http")
    async def guard(request: Request, call_next):
        response = _refusal(request) or await call_next(request)
        for name, value in HEADERS.items():
            response.headers[name] = value
        path = request.url.path
        # Kamera hanya boleh dipakai di halaman pindai.
        camera = "(self)" if path == "/pindai" else "()"
        response.headers["Permissions-Policy"] = f"camera={camera}, geolocation=(), microphone=()"
        response.headers["Cache-Control"] = "no-cache" if path.startswith("/static/") else "no-store"
        return response

    # Mencegah DNS rebinding: situs lain yang mengarahkan domainnya ke 127.0.0.1 akan ditolak.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=list(allowed_hosts))
