from sqlalchemy import ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.veritabani import Base


class KullaniciDB(Base):
    """
    'sifre_ozeti' 'bcrypt.hashpw'un çıktısıdır — ASLA düz metin şifre
    SAKLANMAZ. 'rol', 'uye' ya da 'yonetici' değerini alır (bu
    ayrım 'app/bagimliliklar.py'daki 'get_current_admin'in temelidir).
    """

    __tablename__ = "kullanicilar"

    id: Mapped[int] = mapped_column(primary_key=True)
    kullanici_adi: Mapped[str] = mapped_column(unique=True)
    eposta: Mapped[str]
    sifre_ozeti: Mapped[str]
    rol: Mapped[str] = mapped_column(default="uye")
    olusturma_zamani: Mapped[str]

    # cascade YOK: kullanıcı silme rotası zaten yoktur, biletler denetim
    # amaçlı korunur — bir uye silinse bile geçmiş ödünç almalar ve rezervasyonlar kalır.
    oduncler: Mapped[list["OduncDB"]] = relationship(back_populates="kullanici")
    rezervasyonlar: Mapped[list["RezervasyonDB"]] = relationship(
        back_populates="kullanici"
    )


class KitapDB(Base):
    __tablename__ = "kitaplar"

    id: Mapped[int] = mapped_column(primary_key=True)
    baslik: Mapped[str]
    yazar: Mapped[str]
    isbn: Mapped[str] = mapped_column(unique=True)
    yayin_yili: Mapped[int]
    kategori: Mapped[str]
    raf_kodu: Mapped[str]

    # Bir kitap SİLİNDİĞİNDE bağlı TÜM nüshalar ve rezervasyonlar OTOMATİK silinir.
    nushalar: Mapped[list["NushaDB"]] = relationship(
        back_populates="kitap", cascade="all, delete-orphan"
    )
    rezervasyonlar: Mapped[list["RezervasyonDB"]] = relationship(
        back_populates="kitap", cascade="all, delete-orphan"
    )


class NushaDB(Base):
    # HER bir nüsha BİR kitaba aittir.
    __tablename__ = "nushalar"

    id: Mapped[int] = mapped_column(primary_key=True)
    kitap_id: Mapped[int] = mapped_column(ForeignKey("kitaplar.id"))
    barkod: Mapped[str] = mapped_column(unique=True)
    durum: Mapped[str] = mapped_column(default="rafta")

    kitap: Mapped["KitapDB"] = relationship(back_populates="nushalar")
    oduncler: Mapped[list["OduncDB"]] = relationship(
        back_populates="nusha", cascade="all, delete-orphan"
    )


class OduncDB(Base):
    """
    İade edilmiş ödünç almalar SİLİNMEZ, durum='iade' olarak SAKLANIR
    (denetim amaçlı) — bu yüzden bir nüshanın zaman içinde BİRDEN FAZLA
    ödünç kaydı olabilir (biri aktif, gerisi iade).
    """
    __tablename__ = "oduncler"

    id: Mapped[int] = mapped_column(primary_key=True)
    nusha_id: Mapped[int] = mapped_column(ForeignKey("nushalar.id"))
    kullanici_id: Mapped[int] = mapped_column(ForeignKey("kullanicilar.id"))
    alis_tarihi: Mapped[str]
    son_iade_tarihi: Mapped[str]
    iade_tarihi: Mapped[str | None] = mapped_column(default=None)
    durum: Mapped[str] = mapped_column(default="aktif")
    uzatildi: Mapped[bool] = mapped_column(default=False)

    nusha: Mapped["NushaDB"] = relationship(back_populates="oduncler")
    kullanici: Mapped["KullaniciDB"] = relationship(back_populates="oduncler")


class RezervasyonDB(Base):
    """
    Tamamlanan ya da iptal edilen edilmiş rezervasyonlar SİLİNMEZ, durum='iptal'/'tamamlandı'
    olarak SAKLANIR (denetim amaçlı) — bu yüzden bir kitabın zaman içinde BİRDEN FAZLA
    rezervasyon kaydı olabilir (biri bekliyor, gerisi iptal veya tamamlandı).
    """
    __tablename__ = "rezervasyonlar"

    id: Mapped[int] = mapped_column(primary_key=True)
    kitap_id: Mapped[int] = mapped_column(ForeignKey("kitaplar.id"))
    kullanici_id: Mapped[int] = mapped_column(ForeignKey("kullanicilar.id"))
    olusturma_zamani: Mapped[str]
    durum: Mapped[str] = mapped_column(default="bekliyor")

    kitap: Mapped["KitapDB"] = relationship(back_populates="rezervasyonlar")
    kullanici: Mapped["KullaniciDB"] = relationship(back_populates="rezervasyonlar")

"""
Bir nüsha için EN FAZLA bir AKTİF (durum='aktif') ödnüç kaydına
izin veren kısmi (koşullu) UNIQUE indeks — düz bir UNIQUE(nusha_id)
YETERSİZDİR, çünkü iade edilmiş nüshalar silinmez ve bir nüsha zaman
içinde birden fazla ödünç kaydına sahip olabilir. Uygulama kontrolü
herhangi bir nedenle atlanırsa, bu indeks bir IntegrityError fırlatarak
son bir güvence katmanı sağlar.
"""
Index(
    "ux_oduncler_aktif_nusha",
    OduncDB.nusha_id,
    unique=True,
    sqlite_where=(OduncDB.durum == "aktif"),
)
