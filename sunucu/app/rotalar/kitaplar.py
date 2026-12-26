"""Kitap CRUD rotaları."""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query

from app.bagimliliklar import get_servis, kutuphaneci_gerekli
from app.depo import KutuphaneServisi
from app.modeller import Kitap, KitapOlustur, Nusha, NushaOlustur
from app.orm_modeller import KullaniciDB

router = APIRouter(prefix="/kitaplar", tags=["kitaplar"])


@router.get("", response_model=list[Kitap])
def kitap_liste(
    q: str | None = None,
    kategori: str | None = None,
    sayfa: int = Query(1, ge=1),
    boyut: int = Query(20, ge=1, le=100),
    sirala: Literal["baslik", "yazar", "yayin_yili"] = "baslik",
    servis: KutuphaneServisi = Depends(get_servis),
) -> list[Kitap]:
    """'boyut' bir ÜST SINIR (le=100) alır; kaynak tüketimini önler.
    'sirala' yalnızca 'Literal["baslik", "yazar", "yayin_yili"]' DEĞERLERİNİ kabul eder;
    üçü de geçersiz bir istek SQL'e hiç ULAŞMADAN '422' ile REDDEDİLİR."""
    return servis.kitap_listele(
        sayfa=sayfa, boyut=boyut, q=q, kategori=kategori, sirala=sirala
    )


@router.get("/{kitap_id}", response_model=Kitap)
def kitap_detay(
    kitap_id: int, servis: KutuphaneServisi = Depends(get_servis)
) -> Kitap:
    kitap = servis.kitap_getir(kitap_id)
    if kitap is None:
        raise HTTPException(status_code=404, detail="Kitap bulunamadı")
    return kitap


@router.post("", response_model=Kitap, status_code=201)
def kitap_olustur(
    veri: KitapOlustur,
    _: KullaniciDB = Depends(kutuphaneci_gerekli),
    servis: KutuphaneServisi = Depends(get_servis),
) -> Kitap:
    return servis.kitap_ekle(veri)


@router.put("/{kitap_id}", response_model=Kitap)
def kitap_guncelle(
    kitap_id: int,
    veri: KitapOlustur,
    _: KullaniciDB = Depends(kutuphaneci_gerekli),
    servis: KutuphaneServisi = Depends(get_servis),
) -> Kitap:
    kitap = servis.kitap_guncelle(kitap_id, veri)
    if kitap is None:
        raise HTTPException(status_code=404, detail="Kitap bulunamadı")
    return kitap


@router.delete("/{kitap_id}", status_code=204)
def kitap_sil(
    kitap_id: int,
    _: KullaniciDB = Depends(kutuphaneci_gerekli),
    servis: KutuphaneServisi = Depends(get_servis),
) -> None:
    sonuc = servis.kitap_sil(kitap_id)
    if sonuc == "bulunamadi":
        raise HTTPException(status_code=404, detail="Kitap bulunamadı")
    if sonuc == "aktif_odunc_var":
        raise HTTPException(
            status_code=409,
            detail="Ödünçteki nüshalar iade edilmeden kitap silinemez",
        )


@router.get("/{kitap_id}/nushalar", response_model=list[Nusha])
def nusha_liste(
    kitap_id: int,
    servis: KutuphaneServisi = Depends(get_servis),
) -> list[Nusha]:
    return servis.nusha_listele(kitap_id)


@router.post("/{kitap_id}/nushalar", response_model=Nusha, status_code=201)
def nusha_olustur(
    kitap_id: int,
    veri: NushaOlustur,
    _: KullaniciDB = Depends(kutuphaneci_gerekli),
    servis: KutuphaneServisi = Depends(get_servis),
) -> Nusha:
    return servis.nusha_ekle(kitap_id, veri)
