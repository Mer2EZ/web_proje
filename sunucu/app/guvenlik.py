from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.ayarlar import get_ayarlar
from app.orm_modeller import KullaniciDB


def sifre_ozetle(sifre: str) -> str:
    ozet = bcrypt.hashpw(sifre.encode("utf-8"), bcrypt.gensalt())
    return ozet.decode("utf-8")


def sifre_dogrula(sifre: str, ozet: str) -> bool:
    return bcrypt.checkpw(sifre.encode("utf-8"), ozet.encode("utf-8"))


def token_uret(kullanici: KullaniciDB) -> str:
    ayarlar = get_ayarlar()
    simdi = datetime.now(timezone.utc)
    payload = {
        "sub": str(kullanici.id),
        "rol": kullanici.rol,
        "exp": simdi + timedelta(minutes=ayarlar.access_token_expire_minutes),
    }
    return jwt.encode(payload, ayarlar.secret_key, algorithm=ayarlar.algorithm)


def token_dogrula(token: str) -> dict:
    ayarlar = get_ayarlar()
    return jwt.decode(token, ayarlar.secret_key, algorithms=[ayarlar.algorithm])
