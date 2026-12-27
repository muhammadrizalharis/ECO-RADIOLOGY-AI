"""Merakit aplikasi."""
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import sessionmaker

from .api import auth, exams, manage, referrals, system
from .core import middleware
from .core.config import Settings, load
from .core.database import Base, make_engine
from .core.security import Limiter
from .web import errors, pages
from .web.render import make_templates

HERE = Path(__file__).resolve().parent
QUARTER = 15 * 60


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or load()
    engine = make_engine(settings.database_url)

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        Base.metadata.create_all(engine)
        yield
        engine.dispose()

    app = FastAPI(title="ECO-RADIOLOGY", version="1.0.0", lifespan=lifespan, docs_url=None, redoc_url=None,
                  openapi_url=None)
    app.state.settings, app.state.sessions = settings, sessionmaker(engine, expire_on_commit=False)
    app.state.templates = make_templates(HERE / "templates", settings)
    app.state.login_limiter = Limiter(limit=5, seconds=QUARTER)
    # Lebih longgar: satu alamat bisa dipakai banyak orang, misalnya satu RS di balik proksi.
    app.state.address_limiter = Limiter(limit=50, seconds=QUARTER)
    app.state.code_limiter = Limiter(limit=10, seconds=QUARTER)
    app.state.hospital_code_limiter = Limiter(limit=40, seconds=QUARTER)
    middleware.install(app, settings.allowed_hosts)
    errors.install(app)
    app.mount("/static", StaticFiles(directory=HERE / "static"))
    for module in (system, auth, exams, referrals, manage, pages):
        app.include_router(module.router)
    return app
