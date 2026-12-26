"""Rezervasyon CRUD rotaları — kitap rezervasyonu oluşturma, listeleme ve iptal iş kurallarını uygular."""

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
    """Giriş yapmış kullanıcının YALNIZ KENDİ rezervasyonlarını döner —
    sorgu parametresi YOKTUR, kimin kayıtları isteniyorsa TOKEN belirler."""
    return servis.rezervasyon_listele(kullanici_id=kullanici.id)


@router.get("", response_model=list[RezervasyonCikti])
def rezervasyon_liste(
    _: KullaniciDB = Depends(kutuphaneci_gerekli),
    servis: KutuphaneServisi = Depends(get_servis),
) -> list[RezervasyonCikti]:
    """TÜM rezervasyon kayıtlarını döner — yalnızca kütüphaneci."""
    return servis.rezervasyon_listele()


@router.post("", response_model=RezervasyonCikti, status_code=201)
def rezervasyon_olustur(
    veri: RezervasyonGirdi,
    kullanici: KullaniciDB = Depends(mevcut_kullanici),
    servis: KutuphaneServisi = Depends(get_servis),
) -> RezervasyonCikti:
    """Giriş yapmış kullanıcı adına yeni bir kitap rezervasyonu oluşturur.

    `kullanici_id` istemci gövdesinden DEĞİL, doğrudan doğrulanmış
    token'dan (`mevcut_kullanici`) alınır; böylece bir kullanıcı başka
    bir kullanıcı adına rezervasyon açamaz.
    """
    return servis.rezervasyon_ekle(veri.kitap_id, kullanici.id)


@router.delete("/{rezervasyon_id}", status_code=204)
def rezervasyon_iptal(
    rezervasyon_id: int,
    kullanici: KullaniciDB = Depends(mevcut_kullanici),
    servis: KutuphaneServisi = Depends(get_servis),
) -> None:
    """Sahiplik kontrolü: iptal işlemi `kullanici.id` ile servis katmanına
    devredilir; rezervasyon bulunamazsa ya da giriş yapan kullanıcıya ait
    değilse uygun hata (`404`/`403`) `servis.rezervasyon_iptal(...)`
    tarafından üretilir."""
    servis.rezervasyon_iptal(rezervasyon_id, kullanici.id)