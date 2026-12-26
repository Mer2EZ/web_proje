"""Ödünç CRUD rotaları — ödünç verme, barkodla ödünç, süre uzatma ve iade iş kurallarını uygular."""

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ayarlar import get_ayarlar
from app.bagimliliklar import get_servis, kutuphaneci_gerekli, mevcut_kullanici
from app.bildirim import odunc_bildirimi_yaz
from app.depo import KutuphaneServisi
from app.modeller import BarkodOduncGirdi, OduncCikti, OduncGirdi
from app.orm_modeller import KitapDB, KullaniciDB, NushaDB, RezervasyonDB
from app.veritabani import get_db
from app.ws.yonetici import yonetici

router = APIRouter(prefix="/oduncler", tags=["oduncler"])


def _rezervasyonu_tamamla(db: Session, kullanici_id: int, kitap_id: int) -> None:
    """Ödünç verilen kitaba ait kullanıcının aktif (`bekliyor` / `hazir`)
    rezervasyonlarını `tamamlandi` durumuna çeker. Eğer nüsha başka birine
    verildiyse ve rafta nüsha kalmadıysa açıkta kalan `hazir` kayıtları
    yeniden `bekliyor` sırasına alır."""
    degisti = False
    stmt = select(RezervasyonDB).where(
        RezervasyonDB.kullanici_id == kullanici_id,
        RezervasyonDB.kitap_id == kitap_id,
        RezervasyonDB.durum.in_(("bekliyor", "hazir")),
    )
    rezervasyonlar = db.execute(stmt).scalars().all()
    for rez in rezervasyonlar:
        rez.durum = "tamamlandi"
        degisti = True

    kitap = db.get(KitapDB, kitap_id)
    if kitap is not None and not any(n.durum == "rafta" for n in kitap.nushalar):
        hazir_stmt = select(RezervasyonDB).where(
            RezervasyonDB.kitap_id == kitap_id,
            RezervasyonDB.durum == "hazir",
        )
        for hazir_rez in db.execute(hazir_stmt).scalars().all():
            hazir_rez.durum = "bekliyor"
            degisti = True

    if degisti:
        db.commit()


# Sabit yol (/benim) mutlaka parametreli yoldan (/{odunc_id}) ÖNCE tanımlanmalı;
# aksi halde FastAPI "benim" ifadesini int odunc_id olarak ayrıştırmaya çalışır.
@router.get("/benim", response_model=list[OduncCikti])
def benim_odunclerim(
    kullanici: KullaniciDB = Depends(mevcut_kullanici),
    servis: KutuphaneServisi = Depends(get_servis),
) -> list[OduncCikti]:
    """Giriş yapmış kullanıcının YALNIZ KENDİ ödünç kayıtlarını döner —
    sorgu parametresi YOKTUR, kimin kayıtları isteniyorsa TOKEN belirler."""
    return servis.odunc_listele(kullanici_id=kullanici.id)


@router.get("", response_model=list[OduncCikti])
def odunc_liste(
    gecikmis: bool = False,
    _: KullaniciDB = Depends(kutuphaneci_gerekli),
    servis: KutuphaneServisi = Depends(get_servis),
) -> list[OduncCikti]:
    """TÜM (veya `?gecikmis=true` ise yalnızca gecikmiş aktif) ödünç kayıtlarını döner."""
    return servis.odunc_listele(gecikmis=gecikmis)


@router.post("", response_model=OduncCikti, status_code=201)
async def odunc_ver(
    veri: OduncGirdi,
    background_tasks: BackgroundTasks,
    _: KullaniciDB = Depends(kutuphaneci_gerekli),
    servis: KutuphaneServisi = Depends(get_servis),
    db: Session = Depends(get_db),
) -> OduncCikti:
    odunc = servis.odunc_ver(veri)
    ayarlar = get_ayarlar()
    background_tasks.add_task(
        odunc_bildirimi_yaz,
        ayarlar.bildirim_klasoru,
        odunc.id,
        odunc.kullanici_id,
        odunc.nusha_id,
    )
    nusha = db.get(NushaDB, odunc.nusha_id)
    if nusha is not None:
        _rezervasyonu_tamamla(db, odunc.kullanici_id, nusha.kitap_id)
        await yonetici.yayinla(
            nusha.kitap_id,
            {"tip": "nusha_guncellendi", "nushaId": odunc.nusha_id, "durum": "oduncte"},
        )
    return odunc


@router.post("/barkod", response_model=OduncCikti, status_code=201)
async def barkod_ile_odunc_ver(
    veri: BarkodOduncGirdi,
    background_tasks: BackgroundTasks,
    _: KullaniciDB = Depends(kutuphaneci_gerekli),
    servis: KutuphaneServisi = Depends(get_servis),
    db: Session = Depends(get_db),
) -> OduncCikti:
    odunc = servis.odunc_ver_barkodla(veri.barkod, veri.kullanici_id)
    ayarlar = get_ayarlar()
    background_tasks.add_task(
        odunc_bildirimi_yaz,
        ayarlar.bildirim_klasoru,
        odunc.id,
        odunc.kullanici_id,
        odunc.nusha_id,
    )
    nusha = db.get(NushaDB, odunc.nusha_id)
    if nusha is not None:
        _rezervasyonu_tamamla(db, odunc.kullanici_id, nusha.kitap_id)
        await yonetici.yayinla(
            nusha.kitap_id,
            {"tip": "nusha_guncellendi", "nushaId": odunc.nusha_id, "durum": "oduncte"},
        )
    return odunc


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


@router.post("/{odunc_id}/uzat", response_model=OduncCikti)
def odunc_sure_uzat(
    odunc_id: int,
    kullanici: KullaniciDB = Depends(mevcut_kullanici),
    servis: KutuphaneServisi = Depends(get_servis),
) -> OduncCikti:
    """Rezervasyonu olmayan aktif bir ödüncü bir defaya mahsus 7 gün uzatır."""
    return servis.sure_uzat(odunc_id, kullanici)


@router.post("/{odunc_id}/iade", response_model=OduncCikti)
async def odunc_iade_al(
    odunc_id: int,
    _: KullaniciDB = Depends(kutuphaneci_gerekli),
    servis: KutuphaneServisi = Depends(get_servis),
    db: Session = Depends(get_db),
) -> OduncCikti:
    """Ödünçteki nüshayı iade alır; sıradaki bekleyen rezervasyon `hazir` olduysa
    ilgili üyeye WebSocket üzerinden canlı bildirim gönderir."""
    odunc, hazir_rez = servis.iade_al(odunc_id)
    nusha = db.get(NushaDB, odunc.nusha_id)
    if nusha is not None:
        await yonetici.yayinla(
            nusha.kitap_id,
            {"tip": "nusha_guncellendi", "nushaId": odunc.nusha_id, "durum": "rafta"},
        )
    if hazir_rez is not None:
        kitap = db.get(KitapDB, hazir_rez.kitap_id)
        await yonetici.kullaniciya_gonder(
            hazir_rez.kullanici_id,
            {
                "tip": "rezervasyon_hazir",
                "rezervasyonId": hazir_rez.id,
                "kitapId": hazir_rez.kitap_id,
                "kitapBaslik": kitap.baslik if kitap else f"Kitap #{hazir_rez.kitap_id}",
            },
        )
    return odunc
