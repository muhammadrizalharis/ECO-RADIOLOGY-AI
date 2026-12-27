"""Halaman HTML. Semuanya hanya membaca; setiap perubahan dikirim ke /api dengan header wajib."""
import secrets
from typing import Literal

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import select

from ..api.deps import COOKIE, Admin, CurrentUser, Db, Officer, SignedIn, Staff
from ..api.exams import own_exam
from ..api.referrals import open_referral, summary
from ..imaging import ANATOMIES
from ..models import Hospital, Role, User
from ..schemas.account import RowId
from ..services import audit, consents, dashboard, exams
from ..services.accounts import session_user
from .render import page

router = APIRouter(default_response_class=HTMLResponse, include_in_schema=False)


@router.get("/masuk")
def login(request: Request, db: Db):
    if session_user(db, request.cookies.get(COOKIE, "")):
        return RedirectResponse("/", 303)
    return page(request, "masuk")


@router.get("/")
def home(request: Request, db: Db, user: CurrentUser):
    data = dashboard.for_admin(db) if user.role == Role.ADMIN else dashboard.for_staff(db, user)
    return page(request, "dasbor", user, **data)


@router.get("/pemeriksaan")
def exam_list(request: Request, db: Db, user: Staff, q: str = Query("", max_length=60),
              status: Literal["", "menunggu", "selesai"] = "", hal: int = Query(1, ge=1, le=10_000)):
    rows, total = exams.list_exams(db, user, q.strip(), status, hal)
    return page(request, "pemeriksaan", user, rows=rows, total=total, q=q, status=status, hal=hal,
                last=max(1, -(-total // exams.PAGE)))


@router.get("/pemeriksaan/baru")
def new_exam(request: Request, user: Officer):
    choices = [(anatomy, 1 + secrets.randbelow(999)) for anatomy in ANATOMIES for _ in range(4)]
    return page(request, "pemeriksaan_baru", user, choices=choices)


@router.get("/pemeriksaan/{exam_id}")
def exam_detail(request: Request, exam_id: RowId, db: Db, user: Staff):
    exam = own_exam(db, user, exam_id)
    exams.log_access(db, user, exam, "membuka pemeriksaan")
    db.flush()
    return page(request, "pemeriksaan_rinci", user, exam=exam, source=f"/api/exams/{exam.id}",
                cards=consents.list_consents(db, exam), visits=exams.list_access(db, exam))


@router.get("/pemeriksaan/{exam_id}/kartu")
def new_card(request: Request, exam_id: RowId, db: Db, user: Officer):
    others = db.scalars(select(Hospital).where(Hospital.active, Hospital.id != user.hospital_id).order_by(Hospital.name))
    longest = request.app.state.settings.max_consent_days
    return page(request, "kartu", user, exam=own_exam(db, user, exam_id), hospitals=others.all(),
                days=[d for d in (1, 3, 7, 14, 30, 90, 180, 365) if d <= longest])


@router.get("/pindai")
def scan(request: Request, user: Staff):
    return page(request, "pindai", user)


@router.get("/rujukan")
def referral_list(request: Request, db: Db, user: Staff):
    rows = [(summary(referral), referral.consent.exam) for referral in consents.list_referrals(db, user)]
    return page(request, "rujukan", user, rows=rows)


@router.get("/rujukan/{referral_id}")
def referral_detail(request: Request, referral_id: RowId, db: Db, user: Staff):
    referral = open_referral(db, user, referral_id, "membuka pemeriksaan")
    return page(request, "rujukan_rinci", user, exam=referral.consent.exam, source=f"/api/referrals/{referral.id}",
                expires_at=referral.consent.expires_at)


@router.get("/kelola/rs")
def manage_hospitals(request: Request, db: Db, user: Admin):
    return page(request, "kelola_rs", user, hospitals=db.scalars(select(Hospital).order_by(Hospital.name)).all())


@router.get("/kelola/pengguna")
def manage_users(request: Request, db: Db, user: Admin):
    query = select(User).join(User.hospital).order_by(Hospital.name, User.username)
    hospitals = db.scalars(select(Hospital).where(Hospital.active).order_by(Hospital.name)).all()
    return page(request, "kelola_pengguna", user, users=db.scalars(query).all(), hospitals=hospitals, roles=list(Role))


@router.get("/kelola/audit")
def manage_audit(request: Request, db: Db, user: Admin, tindakan: str = Query("", max_length=30)):
    return page(request, "kelola_audit", user, entries=audit.list_audit(db, tindakan), actions=audit.list_actions(db),
                chosen=tindakan)


@router.get("/akun")
def account(request: Request, user: SignedIn):
    return page(request, "akun", user)


@router.get("/bantuan")
def help_page(request: Request, user: CurrentUser):
    return page(request, "bantuan", user)


@router.get("/{rest:path}")
def missing(rest: str, _user: CurrentUser):
    raise HTTPException(404)
