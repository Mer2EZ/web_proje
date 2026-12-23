from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.bagimliliklar import kutuphaneci_gerekli
from app.gunluk import logger
from app.guvenlik import sifre_dogrula, sifre_ozetle, token_uret
from app.hiz_siniri import hiz_sinirlayici
from app.modeller import Kullanici, KullaniciKayit, Token
from app.orm_modeller import KullaniciDB
from app.veritabani import get_db

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/kullanicilar", response_model=list[Kullanici])
def kullanici_liste(
    _kutuphaneci: KullaniciDB = Depends(kutuphaneci_gerekli),
    db: Session = Depends(get_db),
) -> list[Kullanici]:
    stmt = select(KullaniciDB).order_by(KullaniciDB.id)
    kullanicilar = db.execute(stmt).scalars().all()
    return [Kullanici.model_validate(k, from_attributes=True) for k in kullanicilar]


@router.post("/kayit", response_model=Kullanici, status_code=201)
def auth_kayit(veri: KullaniciKayit, db: Session = Depends(get_db)) -> Kullanici:
    kullanici_db = KullaniciDB(
        kullanici_adi=veri.kullanici_adi,
        eposta=veri.eposta,
        sifre_ozeti=sifre_ozetle(veri.sifre),
        rol="uye",
        olusturma_zamani=datetime.now().isoformat(),
    )
    db.add(kullanici_db)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bu kullanıcı adı zaten kayıtlı",
        ) from None
    db.refresh(kullanici_db)
    return Kullanici.model_validate(kullanici_db, from_attributes=True)


@router.post("/token", response_model=Token, dependencies=[Depends(hiz_sinirlayici)])
def auth_token(
    form_verisi: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
) -> Token:
    kimlik_dogrulama_hatasi = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Kullanıcı adı ya da şifre hatalı",
        headers={"WWW-Authenticate": "Bearer"},
    )
    stmt = select(KullaniciDB).where(KullaniciDB.kullanici_adi == form_verisi.username)
    kullanici = db.execute(stmt).scalar_one_or_none()
    if kullanici is None or not sifre_dogrula(
        form_verisi.password, kullanici.sifre_ozeti
    ):
        logger.warning(
            "basarisiz giris denemesi",
            extra={"event": "guvenlik_olayi", "tur": "basarisiz_giris"},
        )
        raise kimlik_dogrulama_hatasi

    return Token(access_token=token_uret(kullanici))
