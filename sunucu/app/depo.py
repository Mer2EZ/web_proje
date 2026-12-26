"""
SQLAlchemy tabanlı depo.

Hf.6-7'nin 'dict' tabanlı 'Depo'sunun YERİNE geçer; rota fonksiyonlarının
gördüğü ARAYÜZ (metot adları/imzaları) DEĞİŞMEZ — DEĞİŞEN yalnızca
metotların İÇİNİN artık bir veritabanı 'Session'ı KULLANMASIDIR ("iyi bir
API sözleşmesi deponun NASIL çalıştığını GİZLER").
"""

from datetime import datetime, timedelta
from typing import Literal

from fastapi import HTTPException
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import InstrumentedAttribute, Session

from app.modeller import (
    Kitap,
    KitapOlustur,
    Nusha,
    NushaGuncelle,
    NushaOlustur,
    OduncCikti,
    OduncGirdi,
    RezervasyonCikti,
)
from app.orm_modeller import KitapDB, KullaniciDB, NushaDB, OduncDB, RezervasyonDB

# Ödünç alınan kitabın gecikmeye düşme, süre uzatma ve maksimum alınabilecek kitap sınırı
ODUNC_SURESI_GUN = 14
UZATMA_SURESI_GUN = 7
MAX_AKTIF_ODUNC = 3

# '?sirala=' sorgu parametresinin ULAŞABİLECEĞİ TEK yol bu sözlüktür; bir
# kullanıcı girdisi ('sirala=<herhangi_bir_metin>') HİÇBİR ZAMAN doğrudan
# 'order_by()'a bir ham string olarak GEÇİRİLMEZ; yalnızca bu ÖNCEDEN
# tanımlı sütun nesnelerinden BİRİ seçilebilir.
SIRALAMA_ALANLARI: dict[str, InstrumentedAttribute] = {
    "baslik": KitapDB.baslik,
    "yazar": KitapDB.yazar,
    "yayin_yili": KitapDB.yayin_yili,
}


class KutuphaneServisi:
    # kayıtları bir SQLAlchemy 'Session'ı üzerinden yönetir.
    def __init__(self, db: Session) -> None:
        self.db = db

    def _kitap_semasi(self, k: KitapDB) -> Kitap:
        toplam = len(k.nushalar)
        rafta = sum(1 for n in k.nushalar if n.durum == "rafta")
        return Kitap(
            id=k.id,
            baslik=k.baslik,
            yazar=k.yazar,
            isbn=k.isbn,
            yayin_yili=k.yayin_yili,
            kategori=k.kategori,
            raf_kodu=k.raf_kodu,
            toplam_nusha=toplam,
            rafta_nusha=rafta,
        )

    # -- Kitaplar --------------------------------------------------------
    def kitap_ekle(self, veri: KitapOlustur) -> Kitap:
        kitap_db = KitapDB(**veri.model_dump())
        self.db.add(kitap_db)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise HTTPException(status_code=409, detail="Bu ISBN zaten kayıtlı") from None
        self.db.refresh(kitap_db)
        return self._kitap_semasi(kitap_db)

    def kitap_getir(self, kitap_id: int) -> Kitap | None:
        kitap_db = self.db.get(KitapDB, kitap_id)
        return self._kitap_semasi(kitap_db) if kitap_db else None

    def kategori_listele(self) -> list[str]:
        stmt = select(KitapDB.kategori).distinct()
        kategoriler = [k for k in self.db.execute(stmt).scalars().all() if k]
        return sorted(kategoriler, key=str.casefold)

    def kitap_listele(
        self,
        sayfa: int = 1,
        boyut: int = 20,
        q: str | None = None,
        kategori: str | None = None,
        sirala: Literal["baslik", "yazar", "yayin_yili"] = "baslik",
    ) -> list[Kitap]:
        """
        'SIRALAMA_ALANLARI[sirala]': HİÇBİR ham string 'order_by()'a
        GEÇİRİLMEZ; 'sirala' zaten 'Literal["baslik", "yazar", "yayin_yili"]' tip
        kısıtıyla sınırlanmıştır, bu sözlük ikinci bir beyaz liste katmanıdır.
        """
        stmt = select(KitapDB).order_by(SIRALAMA_ALANLARI[sirala])
        if q:
            desen = f"%{q.strip()}%"
            stmt = stmt.where(
                or_(
                    KitapDB.baslik.ilike(desen),
                    KitapDB.yazar.ilike(desen),
                    KitapDB.isbn.ilike(desen),
                )
            )
        if kategori:
            stmt = stmt.where(KitapDB.kategori == kategori)
        stmt = stmt.limit(boyut).offset((sayfa - 1) * boyut)
        return [self._kitap_semasi(k) for k in self.db.execute(stmt).scalars().all()]

    def kitap_guncelle(self, kitap_id: int, veri: KitapOlustur) -> Kitap | None:
        kitap_db = self.db.get(KitapDB, kitap_id)
        if kitap_db is None:
            return None
        for alan, deger in veri.model_dump().items():
            setattr(kitap_db, alan, deger)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise HTTPException(status_code=409, detail="Bu ISBN zaten kayıtlı") from None
        self.db.refresh(kitap_db)
        return self._kitap_semasi(kitap_db)

    def kitap_sil(self, kitap_id: int) -> str:
        """
        Kitabı SİLER (cascade) ya da neden silinemediğini bildirir.

        Dönüş: '"silindi"' | '"bulunamadi"' | '"aktif_odunc_var"'. Bağlı
        nüshalardan HERHANGİ BİRİNİN aktif ('durum='oduncte'') bir
        ödünç varsa silme REDDEDİLİR; yoksa 'relationship'teki
        'cascade="all, delete-orphan"' sayesinde bağlı TÜM nüshalar (ve
        varsa iade edilmiş ödünçler) OTOMATİK olarak kademeli silinir.
        """
        kitap_db = self.db.get(KitapDB, kitap_id)
        if kitap_db is None:
            return "bulunamadi"
        if any(n.durum == "oduncte" for n in kitap_db.nushalar):
            return "aktif_odunc_var"
        self.db.delete(kitap_db)
        self.db.commit()
        return "silindi"

    # -- Nüshalar --------------------------------------------------------
    def nusha_ekle(self, kitap_id: int, veri: NushaOlustur) -> Nusha:
        if self.db.get(KitapDB, kitap_id) is None:
            raise HTTPException(status_code=404, detail="Kitap bulunamadı")
        nusha = NushaDB(kitap_id=kitap_id, barkod=veri.barkod, durum="rafta")
        self.db.add(nusha)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise HTTPException(status_code=409, detail="Bu barkod zaten kayıtlı") from None
        self.db.refresh(nusha)
        return Nusha.model_validate(nusha, from_attributes=True)

    def nusha_listele(self, kitap_id: int) -> list[Nusha]:
        if self.db.get(KitapDB, kitap_id) is None:
            raise HTTPException(status_code=404, detail="Kitap bulunamadı")
        stmt = select(NushaDB).where(NushaDB.kitap_id == kitap_id)
        return [
            Nusha.model_validate(n, from_attributes=True)
            for n in self.db.execute(stmt).scalars().all()
        ]

    def nusha_guncelle(
        self, kitap_id: int, nusha_id: int, veri: NushaGuncelle
    ) -> Nusha:
        nusha = self.db.get(NushaDB, nusha_id)
        if nusha is None or nusha.kitap_id != kitap_id:
            raise HTTPException(status_code=404, detail="Nüsha bulunamadı")
        if veri.durum is not None:
            if nusha.durum == "oduncte":
                raise HTTPException(
                    status_code=409,
                    detail="Ödünçteki nüshanın durumu değiştirilemez",
                )
            nusha.durum = veri.durum
        if veri.barkod is not None:
            nusha.barkod = veri.barkod
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise HTTPException(status_code=409, detail="Bu barkod zaten kayıtlı") from None
        self.db.refresh(nusha)
        return Nusha.model_validate(nusha, from_attributes=True)

    def nusha_sil(self, kitap_id: int, nusha_id: int) -> None:
        nusha = self.db.get(NushaDB, nusha_id)
        if nusha is None or nusha.kitap_id != kitap_id:
            raise HTTPException(status_code=404, detail="Nüsha bulunamadı")
        if nusha.durum == "oduncte":
            raise HTTPException(status_code=409, detail="Ödünçteki nüsha silinemez")
        self.db.delete(nusha)
        self.db.commit()

    def barkod_ile_nusha_getir(self, barkod: str) -> NushaDB | None:
        stmt = select(NushaDB).where(NushaDB.barkod == barkod)
        return self.db.execute(stmt).scalars().first()

    # -- Ödünçler --------------------------------------------------------
    def aktif_odunc_sayisi(self, kullanici_id: int) -> int:
        stmt = select(func.count()).select_from(OduncDB).where(
            OduncDB.kullanici_id == kullanici_id, OduncDB.durum == "aktif"
        )
        return self.db.scalar(stmt) or 0

    def odunc_ver(self, veri: OduncGirdi) -> OduncCikti:
        nusha = self.db.get(NushaDB, veri.nusha_id)
        if nusha is None:
            raise HTTPException(status_code=404, detail="Nüsha bulunamadı")
        if self.db.get(KullaniciDB, veri.kullanici_id) is None:
            raise HTTPException(status_code=404, detail="Kullanıcı bulunamadı")
        if nusha.durum != "rafta":
            raise HTTPException(status_code=409, detail="Nüsha rafta değil")
        if self.aktif_odunc_sayisi(veri.kullanici_id) >= MAX_AKTIF_ODUNC:
            raise HTTPException(status_code=409, detail="Ödünç limiti dolu")

        simdi = datetime.now()
        nusha.durum = "oduncte"
        odunc = OduncDB(
            **veri.model_dump(),
            alis_tarihi=simdi.isoformat(),
            son_iade_tarihi=(simdi + timedelta(days=ODUNC_SURESI_GUN)).isoformat(),
            durum="aktif",
            uzatildi=False,
        )
        self.db.add(odunc)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise HTTPException(status_code=409, detail="Nüsha zaten ödünçte") from None
        self.db.refresh(odunc)
        return OduncCikti.model_validate(odunc, from_attributes=True)

    def odunc_ver_barkodla(self, barkod: str, kullanici_id: int) -> OduncCikti:
        nusha = self.barkod_ile_nusha_getir(barkod)
        if nusha is None:
            raise HTTPException(status_code=404, detail="Nüsha bulunamadı")
        return self.odunc_ver(OduncGirdi(nusha_id=nusha.id, kullanici_id=kullanici_id))

    def iade_al(self, odunc_id: int) -> tuple[OduncCikti, RezervasyonCikti | None]:
        odunc = self.db.get(OduncDB, odunc_id)
        if odunc is None:
            raise HTTPException(status_code=404, detail="Ödünç kaydı bulunamadı")
        if odunc.durum != "aktif":
            raise HTTPException(status_code=409, detail="Bu ödünç zaten iade edilmiş")
        odunc.durum = "iade"
        odunc.iade_tarihi = datetime.now().isoformat()
        nusha = self.db.get(NushaDB, odunc.nusha_id)
        siradaki_rez: RezervasyonDB | None = None
        if nusha is not None:
            nusha.durum = "rafta"
            stmt = (
                select(RezervasyonDB)
                .where(
                    RezervasyonDB.kitap_id == nusha.kitap_id,
                    RezervasyonDB.durum == "bekliyor",
                )
                .order_by(
                    RezervasyonDB.olusturma_zamani.asc(),
                    RezervasyonDB.id.asc(),
                )
            )
            siradaki_rez = self.db.execute(stmt).scalars().first()
            if siradaki_rez is not None:
                siradaki_rez.durum = "hazir"
        self.db.commit()
        self.db.refresh(odunc)
        hazir_cikti: RezervasyonCikti | None = None
        if siradaki_rez is not None:
            self.db.refresh(siradaki_rez)
            hazir_cikti = RezervasyonCikti.model_validate(
                siradaki_rez, from_attributes=True
            )
        return OduncCikti.model_validate(odunc, from_attributes=True), hazir_cikti

    def sure_uzat(self, odunc_id: int, kullanici: KullaniciDB) -> OduncCikti:
        odunc = self.db.get(OduncDB, odunc_id)
        if odunc is None:
            raise HTTPException(status_code=404, detail="Ödünç kaydı bulunamadı")
        if odunc.kullanici_id != kullanici.id and kullanici.rol != "kutuphaneci":
            raise HTTPException(status_code=403, detail="Yetkiniz yok")
        if odunc.durum != "aktif":
            raise HTTPException(
                status_code=409,
                detail="Yalnızca aktif ödünçlerin süresi uzatılabilir",
            )
        if odunc.uzatildi:
            raise HTTPException(
                status_code=409,
                detail="Ödünç süresi yalnızca bir kez uzatılabilir",
            )
        nusha = self.db.get(NushaDB, odunc.nusha_id)
        if nusha is not None:
            rez_stmt = select(RezervasyonDB).where(
                RezervasyonDB.kitap_id == nusha.kitap_id,
                RezervasyonDB.durum.in_(("bekliyor", "hazir")),
            )
            if self.db.execute(rez_stmt).scalars().first() is not None:
                raise HTTPException(
                    status_code=409,
                    detail="Kitap için bekleyen rezervasyon bulunduğundan süre uzatılamaz",
                )

        yeni_son_iade = datetime.fromisoformat(odunc.son_iade_tarihi) + timedelta(
            days=UZATMA_SURESI_GUN
        )
        odunc.son_iade_tarihi = yeni_son_iade.isoformat()
        odunc.uzatildi = True
        self.db.commit()
        self.db.refresh(odunc)
        return OduncCikti.model_validate(odunc, from_attributes=True)

    def odunc_getir(self, odunc_id: int) -> OduncCikti | None:
        odunc = self.db.get(OduncDB, odunc_id)
        return OduncCikti.model_validate(odunc, from_attributes=True) if odunc else None

    def odunc_listele(
        self, kullanici_id: int | None = None, gecikmis: bool = False
    ) -> list[OduncCikti]:
        stmt = select(OduncDB)
        if kullanici_id is not None:
            stmt = stmt.where(OduncDB.kullanici_id == kullanici_id)
        if gecikmis:
            simdi_iso = datetime.now().isoformat()
            stmt = stmt.where(
                OduncDB.durum == "aktif",
                OduncDB.son_iade_tarihi < simdi_iso,
            )
        return [
            OduncCikti.model_validate(o, from_attributes=True)
            for o in self.db.execute(stmt).scalars().all()
        ]

    # -- Rezervasyonlar --------------------------------------------------
    def rezervasyon_ekle(self, kitap_id: int, kullanici_id: int) -> RezervasyonCikti:
        kitap = self.db.get(KitapDB, kitap_id)
        if kitap is None:
            raise HTTPException(status_code=404, detail="Kitap bulunamadı")
        if any(n.durum == "rafta" for n in kitap.nushalar):
            raise HTTPException(
                status_code=409, detail="Rafta müsait nüsha varken rezervasyon yapılamaz"
            )
        stmt = select(RezervasyonDB).where(
            RezervasyonDB.kitap_id == kitap_id,
            RezervasyonDB.kullanici_id == kullanici_id,
            RezervasyonDB.durum.in_(("bekliyor", "hazir")),
        )
        if self.db.execute(stmt).scalars().first() is not None:
            raise HTTPException(status_code=409, detail="Zaten sıradasınız")

        rez = RezervasyonDB(
            kitap_id=kitap_id,
            kullanici_id=kullanici_id,
            olusturma_zamani=datetime.now().isoformat(),
            durum="bekliyor",
        )
        self.db.add(rez)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise HTTPException(status_code=409, detail="Zaten sıradasınız") from None
        self.db.refresh(rez)
        return RezervasyonCikti.model_validate(rez, from_attributes=True)

    def rezervasyon_listele(
        self, kullanici_id: int | None = None
    ) -> list[RezervasyonCikti]:
        stmt = select(RezervasyonDB)
        if kullanici_id is not None:
            stmt = stmt.where(RezervasyonDB.kullanici_id == kullanici_id)
        return [
            RezervasyonCikti.model_validate(r, from_attributes=True)
            for r in self.db.execute(stmt).scalars().all()
        ]

    def rezervasyon_iptal(self, rezervasyon_id: int, kullanici_id: int) -> None:
        rez = self.db.get(RezervasyonDB, rezervasyon_id)
        if rez is None:
            raise HTTPException(status_code=404, detail="Rezervasyon bulunamadı")
        if rez.kullanici_id != kullanici_id:
            raise HTTPException(status_code=403, detail="Yetkiniz yok")
        rez.durum = "iptal"
        self.db.commit()
