"""Kata sandi, token, dan pembatas percobaan."""
import hashlib
import hmac
import secrets
import threading
import time
from collections import defaultdict, deque

_COST = {"n": 2**15, "r": 8, "p": 1, "maxmem": 64 * 1024 * 1024}
# Tiap hash memakai 32 MB. Tanpa batas ini, banyak percobaan masuk sekaligus bisa menghabiskan memori.
_SLOTS = threading.BoundedSemaphore(4)


def _scrypt(password: str, salt: bytes) -> bytes:
    with _SLOTS:
        return hashlib.scrypt(password.encode(), salt=salt, **_COST)


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    return f"{salt.hex()}:{_scrypt(password, salt).hex()}"


# Dipakai saat akun tidak ada, supaya lama jawabannya sama dan nama akun tidak bisa ditebak.
_DUMMY = hash_password(secrets.token_hex(16))


def verify_password(password: str, stored: str | None) -> bool:
    salt, digest = (stored or _DUMMY).split(":")
    candidate = _scrypt(password, bytes.fromhex(salt))
    return hmac.compare_digest(candidate, bytes.fromhex(digest)) and stored is not None


def new_token() -> str:
    return secrets.token_urlsafe(32)


def digest(secret: str) -> str:
    """Yang disimpan di basis data hanya sidiknya, sehingga isi basis data tidak bisa dipakai masuk."""
    return hashlib.sha256(secret.encode()).hexdigest()


class Limiter:
    """Membatasi jumlah percobaan per kunci dalam rentang waktu tertentu."""

    def __init__(self, limit: int, seconds: float, max_keys: int = 10_000):
        self.limit, self.seconds, self.max_keys = limit, seconds, max_keys
        self._events: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def _trim(self, key: str) -> deque[float]:
        events, oldest = self._events[key], time.monotonic() - self.seconds
        while events and events[0] < oldest:
            events.popleft()
        if not events:
            del self._events[key]
        return events

    def take(self, key: str) -> bool:
        """Catat satu percobaan. False berarti jatahnya sudah habis.

        Dihitung sebelum kata sandi diperiksa, supaya percobaan yang dikirim serentak tetap terbatas.
        """
        with self._lock:
            if len(self._trim(key)) >= self.limit:
                return False
            if len(self._events) >= self.max_keys:
                for old in list(self._events):
                    self._trim(old)
            self._events[key].append(time.monotonic())
            return True

    def give_back(self, key: str) -> None:
        """Kembalikan satu jatah karena percobaannya berhasil."""
        with self._lock:
            if self._trim(key):
                self._events[key].pop()

    def reset(self, key: str) -> None:
        with self._lock:
            self._events.pop(key, None)
