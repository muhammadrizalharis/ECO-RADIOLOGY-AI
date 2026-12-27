from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from ..models import Role

# SQLite menolak bilangan yang lebih besar dari 64 bit, jadi ditolak sejak awal.
RowId = Annotated[int, Field(ge=1, le=2**63 - 1)]
Username = Annotated[str, StringConstraints(to_lower=True, pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]{2,31}$")]
Name = Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^[^\W\d_][\w .,'-]{1,59}$")]
Password = Annotated[str, StringConstraints(min_length=10, max_length=128)]


class Credentials(BaseModel):
    username: Username
    password: Annotated[str, StringConstraints(max_length=128)]


class PasswordChange(BaseModel):
    old: Annotated[str, StringConstraints(max_length=128)]
    new: Password


class NewAdmin(BaseModel):
    """Dipakai perintah buat-admin."""

    username: Username
    name: Name
    password: Password
    hospital: Name


class NewUser(BaseModel):
    username: Username
    name: Name
    role: Role
    hospital_id: RowId


class UserUpdate(BaseModel):
    role: Role
    active: bool


class HospitalData(BaseModel):
    name: Name
    city: Name
    active: bool = True


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    name: str
    role: Role
    hospital: "HospitalOut"
    active: bool
    temporary_password: bool


class HospitalOut(HospitalData):
    model_config = ConfigDict(from_attributes=True)

    id: int


class TemporaryPassword(BaseModel):
    """Kata sandi sementara hanya dikirim sekali, saat dibuat."""

    username: str
    password: str
