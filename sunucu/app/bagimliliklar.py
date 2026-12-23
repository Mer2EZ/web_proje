from collections.abc import Generator

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.depo import KutuphaneServisi
from app.guvenlik import token_dogrula
from app.orm_modeller import KullaniciDB
from app.veritabani import SessionLocal

oauth2_semasi = OAuth2PasswordBearer(tokenUrl="/auth/token")


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_servis(db: Session = Depends(get_db)) -> KutuphaneServisi:
    return KutuphaneServisi(db)


def mevcut_kullanici(
    token: str = Depends(oauth2_semasi),
    db: Session = Depends(get_db),
) -> KullaniciDB:
    try:
        yuk = token_dogrula(token)
        kullanici_adi = yuk.get("sub")
        if not isinstance(kullanici_adi, str):
            raise HTTPException(status_code=401, detail="Geçersiz token")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Geçersiz veya süresi dolmuş token") from None

    kullanici = (
        db.execute(select(KullaniciDB).where(KullaniciDB.kullanici_adi == kullanici_adi))
        .scalars()
        .first()
    )
    if kullanici is None:
        raise HTTPException(status_code=401, detail="Kullanıcı bulunamadı")
    return kullanici


def kutuphaneci_gerekli(
    kullanici: KullaniciDB = Depends(mevcut_kullanici),
) -> KullaniciDB:
    if kullanici.rol != "kutuphaneci":
        raise HTTPException(status_code=403, detail="Yetkiniz yok")
    return kullanici
