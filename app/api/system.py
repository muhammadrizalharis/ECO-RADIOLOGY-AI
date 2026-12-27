"""Pemeriksaan kesehatan dan gambar kecil phantom."""
from typing import Annotated

from fastapi import APIRouter, Path, Response

from ..imaging.phantom import MAX_NUMBER
from ..schemas.exam import Anatomy
from ..services import viewing
from .deps import Db, Staff

router = APIRouter(prefix="/api", tags=["sistem"])


@router.get("/health")
def health() -> dict:
    """Dipakai Docker untuk tahu aplikasinya siap."""
    return {"status": "ok"}


@router.get("/phantoms/{anatomy}/{number}.png", response_class=Response)
def phantom_preview(anatomy: Anatomy, number: Annotated[int, Path(ge=1, le=MAX_NUMBER)], db: Db, _user: Staff):
    """Irisan tengah sebuah phantom."""
    db.commit()
    return Response(viewing.preview(anatomy, number), media_type="image/png")
