"""Templat Jinja2 dan cara menampilkan waktu."""
from datetime import UTC, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from fastapi import Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from jinja2 import Environment, FileSystemLoader, StrictUndefined

from ..core.config import Settings
from ..imaging import ANATOMIES
from ..models import User

MONTHS = "Jan Feb Mar Apr Mei Jun Jul Agu Sep Okt Nov Des".split()


def make_templates(folder: Path, settings: Settings) -> Jinja2Templates:
    zone = ZoneInfo(settings.timezone)

    def local_time(moment: datetime) -> str:
        local = moment.replace(tzinfo=UTC).astimezone(zone)
        return f"{local.day} {MONTHS[local.month - 1]} {local.year}, {local:%H.%M}"

    # Autoescape selalu aktif: teks dari pengguna tidak pernah menjadi HTML.
    env = Environment(loader=FileSystemLoader(folder), autoescape=True, undefined=StrictUndefined,
                      trim_blocks=True, lstrip_blocks=True)
    env.filters["waktu"] = local_time
    env.globals.update(bagian_tubuh=ANATOMIES, zona_waktu=settings.timezone)
    return Jinja2Templates(env=env)


def page(request: Request, name: str, user: User | None = None, code: int = 200, **values) -> HTMLResponse:
    return request.app.state.templates.TemplateResponse(
        request, f"{name}.html", {"user": user, "path": request.url.path, **values}, status_code=code)
