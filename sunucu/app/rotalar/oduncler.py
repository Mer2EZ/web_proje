from fastapi import APIRouter, Depends, HTTPException

from app.bagimliliklar import get_servis, kutuphaneci_gerekli, mevcut_kullanici
from app.depo import KutuphaneServisi
from app.modeller import BarkodOduncGirdi, OduncCikti, OduncGirdi
from app.orm_modeller import KullaniciDB

router = APIRouter(prefix="/oduncler", tags=["oduncler"])


# Sabit yol (/benim) mutlaka parametreli yoldan (/{odunc_id}) ÖNCE tanımlanmalı
@router.get("/benim", response_model=list[OduncCikti])
def benim_odunclerim(
    kullanici: KullaniciDB = Depends(mevcut_kullanici),
    servis: KutuphaneServisi = Depends(get_servis),
) -> list[OduncCikti]:
    return servis.odunc_listele(kullanici_id=kullanici.id)


@router.get("", response_model=list[OduncCikti])
def odunc_liste(
    _: KullaniciDB = Depends(kutuphaneci_gerekli),
    servis: KutuphaneServisi = Depends(get_servis),
) -> list[OduncCikti]:
    return servis.odunc_listele()


@router.post("", response_model=OduncCikti, status_code=201)
def odunc_ver(
    veri: OduncGirdi,
    _: KullaniciDB = Depends(kutuphaneci_gerekli),
    servis: KutuphaneServisi = Depends(get_servis),
) -> OduncCikti:
    return servis.odunc_ver(veri)


@router.post("/barkod", response_model=OduncCikti, status_code=201)
def barkod_ile_odunc_ver(
    veri: BarkodOduncGirdi,
    _: KullaniciDB = Depends(kutuphaneci_gerekli),
    servis: KutuphaneServisi = Depends(get_servis),
) -> OduncCikti:
    return servis.odunc_ver_barkodla(veri.barkod, veri.kullanici_id)


@router.get("/{odunc_id}", response_model=OduncCikti)
def odunc_detay(
    odunc_id: int,
    kullanici: KullaniciDB = Depends(mevcut_kullanici),
    servis: KutuphaneServisi = Depends(get_servis),
) -> OduncCikti:
    odunc = servis.odunc_getir(odunc_id)
    if odunc is None:
        raise HTTPException(status_code=404, detail="Ödünç kaydı bulunamadı")
    if odunc.kullanici_id != kullanici.id and kullanici.rol != "kutuphaneci":
        raise HTTPException(status_code=403, detail="Yetkiniz yok")
    return odunc


@router.post("/{odunc_id}/iade", response_model=OduncCikti)
def odunc_iade_al(
    odunc_id: int,
    _: KullaniciDB = Depends(kutuphaneci_gerekli),
    servis: KutuphaneServisi = Depends(get_servis),
) -> OduncCikti:
    return servis.iade_al(odunc_id)
