from fastapi import APIRouter, Depends

from app.bagimliliklar import get_servis, kutuphaneci_gerekli, mevcut_kullanici
from app.depo import KutuphaneServisi
from app.modeller import RezervasyonCikti, RezervasyonGirdi
from app.orm_modeller import KullaniciDB

router = APIRouter(prefix="/rezervasyonlar", tags=["rezervasyonlar"])


@router.get("/benim", response_model=list[RezervasyonCikti])
def benim_rezervasyonlarim(
    kullanici: KullaniciDB = Depends(mevcut_kullanici),
    servis: KutuphaneServisi = Depends(get_servis),
) -> list[RezervasyonCikti]:
    return servis.rezervasyon_listele(kullanici_id=kullanici.id)


@router.get("", response_model=list[RezervasyonCikti])
def rezervasyon_liste(
    _: KullaniciDB = Depends(kutuphaneci_gerekli),
    servis: KutuphaneServisi = Depends(get_servis),
) -> list[RezervasyonCikti]:
    return servis.rezervasyon_listele()


@router.post("", response_model=RezervasyonCikti, status_code=201)
def rezervasyon_olustur(
    veri: RezervasyonGirdi,
    kullanici: KullaniciDB = Depends(mevcut_kullanici),
    servis: KutuphaneServisi = Depends(get_servis),
) -> RezervasyonCikti:
    return servis.rezervasyon_ekle(veri.kitap_id, kullanici.id)


@router.delete("/{rezervasyon_id}", status_code=204)
def rezervasyon_iptal(
    rezervasyon_id: int,
    kullanici: KullaniciDB = Depends(mevcut_kullanici),
    servis: KutuphaneServisi = Depends(get_servis),
) -> None:
    servis.rezervasyon_iptal(rezervasyon_id, kullanici.id)
