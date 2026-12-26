"""
Örnek kütüphane verisi yükleyen kod.
Çalıştırma: `python -m app.tohum` (proje kökünden, .venv etkinken).
"""

from datetime import datetime, timedelta

from sqlalchemy import select

from app.guvenlik import sifre_ozetle
from app.orm_modeller import KitapDB, KullaniciDB, NushaDB, OduncDB
from app.veritabani import Base, SessionLocal, engine


def ornek_veri_yukle() -> None:
    """
    Veritabanı BOŞSA birkaç örnek kitap/nüsha VE bir yönetici + bir müşteri hesabı ekler.
    """
    db = SessionLocal()
    try:
        if db.execute(select(KitapDB)).scalars().first() is not None:
            print("Veritabanında kayıt zaten var, tohumlama atlandı.")
            return

        simdi = datetime.now()
        simdi_iso = simdi.isoformat()

        kutuphaneci = KullaniciDB(
            kullanici_adi="kutuphaneci",
            eposta="kutuphaneci@ktu.edu.tr",
            sifre_ozeti=sifre_ozetle("kutuphaneci123"),
            rol="kutuphaneci",
            olusturma_zamani=simdi_iso,
        )
        uye1 = KullaniciDB(
            kullanici_adi="uye1",
            eposta="uye1@ktu.edu.tr",
            sifre_ozeti=sifre_ozetle("uye12345"),
            rol="uye",
            olusturma_zamani=simdi_iso,
        )
        db.add_all([kutuphaneci, uye1])

        k1 = KitapDB(
            baslik="Kürk Mantolu Madonna",
            yazar="Sabahattin Ali",
            isbn="9789753638029",
            yayin_yili=1943,
            kategori="Roman",
            raf_kodu="EDB-A12",
        )
        k2 = KitapDB(
            baslik="Tutunamayanlar",
            yazar="Oğuz Atay",
            isbn="9789754700114",
            yayin_yili=1972,
            kategori="Roman",
            raf_kodu="EDB-A18",
        )
        k3 = KitapDB(
            baslik="Clean Code",
            yazar="Robert C. Martin",
            isbn="9780132350884",
            yayin_yili=2008,
            kategori="Bilgisayar & Yazılım",
            raf_kodu="BLM-C04",
        )
        db.add_all([k1, k2, k3])
        db.flush() # id'lerin atanması için commit beklemeden flush yeterli

        # gecikme durumunu kontrol için eklenen gecikmiş ödünç kitap
        n_gecikmis = NushaDB(kitap_id=k2.id, barkod="KTP-2001", durum="oduncte")
        db.add_all([
            NushaDB(kitap_id=k1.id, barkod="KTP-1001", durum="rafta"),
            NushaDB(kitap_id=k1.id, barkod="KTP-1002", durum="rafta"),
            n_gecikmis,
            NushaDB(kitap_id=k3.id, barkod="KTP-3001", durum="rafta"),
            NushaDB(kitap_id=k3.id, barkod="KTP-3002", durum="rafta"),
        ])
        db.flush()

        db.add(
            OduncDB(
                nusha_id=n_gecikmis.id,
                kullanici_id=uye1.id,
                alis_tarihi=(simdi - timedelta(days=20)).isoformat(),
                son_iade_tarihi=(simdi - timedelta(days=6)).isoformat(),
                iade_tarihi=None,
                durum="aktif",
            )
        )
        db.commit()
        print("Örnek kullanıcılar, kitaplar, nüshalar ve gecikmiş ödünç eklendi.")
    finally:
        db.close()


if __name__ == "__main__":
    Base.metadata.create_all(engine)
    ornek_veri_yukle()
