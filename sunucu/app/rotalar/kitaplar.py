"""Kitap ve nüsha CRUD rotaları."""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query

from app.bagimliliklar import get_servis, kutuphaneci_gerekli
from app.depo import KutuphaneServisi
from app.modeller import Kitap, KitapOlustur, Nusha, NushaGuncelle, NushaOlustur
from app.orm_modeller import KullaniciDB
from app.ws.yonetici import yonetici

router = APIRouter(prefix="/kitaplar", tags=["kitaplar"])


@router.get("", response_model=list[Kitap])
def kitap_liste(
    q: str | None = Query(None, max_length=100),
    kategori: str | None = None,
    sayfa: int = Query(1, ge=1),
    boyut: int = Query(20, ge=1, le=100),
    sirala: Literal["baslik", "yazar", "yayin_yili"] = "baslik",
    servis: KutuphaneServisi = Depends(get_servis),
) -> list[Kitap]:
    """'q' (max_length=100) ve 'boyut' (le=100) üst sınır alır; kaynak tüketimini önler.
    'sirala' yalnızca 'Literal["baslik", "yazar", "yayin_yili"]' DEĞERLERİNİ kabul eder;
    geçersiz bir istek SQL'e hiç ULAŞMADAN '422' ile REDDEDİLİR."""
    return servis.kitap_listele(
        sayfa=sayfa, boyut=boyut, q=q, kategori=kategori, sirala=sirala
    )


@router.get("/kategoriler", response_model=list[str])
def kategori_liste(
    servis: KutuphaneServisi = Depends(get_servis),
) -> list[str]:
    """Katalogda fiilen kayıtlı olan tekil kategorileri döner."""
    return servis.kategori_listele()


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


@router.patch("/{kitap_id}/nushalar/{nusha_id}", response_model=Nusha)
async def nusha_guncelle(
    kitap_id: int,
    nusha_id: int,
    veri: NushaGuncelle,
    _: KullaniciDB = Depends(kutuphaneci_gerekli),
    servis: KutuphaneServisi = Depends(get_servis),
) -> Nusha:
    nusha = servis.nusha_guncelle(kitap_id, nusha_id, veri)
    await yonetici.yayinla(
        kitap_id,
        {"tip": "nusha_guncellendi", "nushaId": nusha.id, "durum": nusha.durum},
    )
    return nusha


@router.delete("/{kitap_id}/nushalar/{nusha_id}", status_code=204)
def nusha_sil(
    kitap_id: int,
    nusha_id: int,
    _: KullaniciDB = Depends(kutuphaneci_gerekli),
    servis: KutuphaneServisi = Depends(get_servis),
) -> None:
    servis.nusha_sil(kitap_id, nusha_id)
