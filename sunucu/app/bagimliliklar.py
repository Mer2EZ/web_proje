#Rota fonksiyonlarına enjekte edilen bağımlılıklar.

from collections.abc import Generator

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.depo import KutuphaneServisi
from app.guvenlik import token_dogrula
from app.orm_modeller import KullaniciDB
from app.veritabani import get_db

"""
tokenUrl, /docs sayfasındaki Authorize butonunun token İSTEYECEĞİ uç noktayı
belirtir; bu satırın kendisi bir istek ATMAZ, yalnızca /docs'un ve
OAuth2PasswordBearer'ın Authorization: Bearer başlığını NEREDEN beklediğini TANIMLAR.
"""
oauth2_semasi = OAuth2PasswordBearer(tokenUrl="/auth/token")


def get_servis(db: Session = Depends(get_db)) -> KutuphaneServisi:
    """
    Rota fonksiyonlarına, bu isteğe ÖZEL bir veritabanı Session'ıyla
    kurulmuş bir Depo nesnesi enjekte eder.

    ZİNCİRLEME bağımlılık: get_depo'nun kendisi bir Depends(get_db) alır —
    rota fonksiyonlarındaki 'depo: Depo = Depends(get_depo)' yazımı
    Hf.6-7'den TEK BİR karakter değişmeden kalır; değişen yalnızca
    get_depo'nun İÇİNDE artık bir Python dict YERİNE bir veritabanı
    Session kullanılmasıdır ("aynı mekanizma, farklı bağımlılık").
    """
    return KutuphaneServisi(db)


def mevcut_kullanici(
    token: str = Depends(oauth2_semasi),
    db: Session = Depends(get_db),
) -> KullaniciDB:

    """
    'Authorization: Bearer <token>' başlığını doğrulayıp o token'a
    karşılık gelen 'KullaniciDB' satırını döner.

    Token HİÇ YOKSA 'OAuth2PasswordBearer'ın kendisi zaten 401 fırlatır;
    token VARSA ama imzası/'exp'i GEÇERSİZSE ya da 'sub'daki kimliğe
    karşılık gelen kullanıcı ARTIK yoksa burada 401 fırlatılır — "SEN
    kimsin, önce kimliğini kanıtla" (Ünite 3).
    """

    kimlik_dogrulama_hatasi = HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Kimlik doğrulanamadı",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        yuk = token_dogrula(token)
        kullanici_id = int(yuk.get("sub", ""))
    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise kimlik_dogrulama_hatasi from None

    kullanici = db.get(KullaniciDB, kullanici_id)
    if kullanici is None:
        raise kimlik_dogrulama_hatasi
    return kullanici


def kutuphaneci_gerekli(
    kullanici: KullaniciDB = Depends(mevcut_kullanici),
) -> KullaniciDB:
    """
    'get_current_user'a DAYANAN ikinci bir zincirleme bağımlılık —
    kullanıcı GEÇERLİ (401 aşaması geçildi) ama rolü 'kutuphaneci' DEĞİLSE
    403 fırlatır: "SENİ tanıyorum, ama bu işleme iznin yok" (Ünite 3).
    """
    if kullanici.rol != "kutuphaneci":
        raise HTTPException(status_code=403, detail="Yetkiniz yok")
    return kullanici
