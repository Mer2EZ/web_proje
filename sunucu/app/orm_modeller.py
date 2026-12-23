from sqlalchemy import ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.veritabani import Base


class KullaniciDB(Base):
    __tablename__ = "kullanicilar"

    id: Mapped[int] = mapped_column(primary_key=True)
    kullanici_adi: Mapped[str] = mapped_column(unique=True)
    eposta: Mapped[str]
    sifre_ozeti: Mapped[str]
    rol: Mapped[str] = mapped_column(default="uye")
    olusturma_zamani: Mapped[str]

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

    nushalar: Mapped[list["NushaDB"]] = relationship(
        back_populates="kitap", cascade="all, delete-orphan"
    )
    rezervasyonlar: Mapped[list["RezervasyonDB"]] = relationship(
        back_populates="kitap", cascade="all, delete-orphan"
    )


class NushaDB(Base):
    __tablename__ = "nushalar"

    id: Mapped[int] = mapped_column(primary_key=True)
    kitap_id: Mapped[int] = mapped_column(ForeignKey("kitaplar.id"))
    barkod: Mapped[str] = mapped_column(unique=True)
    durum: Mapped[str] = mapped_column(default="rafta")

    kitap: Mapped["KitapDB"] = relationship(back_populates="nushalar")
    oduncler: Mapped[list["OduncDB"]] = relationship(back_populates="nusha")


class OduncDB(Base):
    __tablename__ = "oduncler"

    id: Mapped[int] = mapped_column(primary_key=True)
    nusha_id: Mapped[int] = mapped_column(ForeignKey("nushalar.id"))
    kullanici_id: Mapped[int] = mapped_column(ForeignKey("kullanicilar.id"))
    alis_tarihi: Mapped[str]
    son_iade_tarihi: Mapped[str]
    iade_tarihi: Mapped[str | None] = mapped_column(default=None)
    durum: Mapped[str] = mapped_column(default="aktif")

    nusha: Mapped["NushaDB"] = relationship(back_populates="oduncler")
    kullanici: Mapped["KullaniciDB"] = relationship(back_populates="oduncler")


class RezervasyonDB(Base):
    __tablename__ = "rezervasyonlar"

    id: Mapped[int] = mapped_column(primary_key=True)
    kitap_id: Mapped[int] = mapped_column(ForeignKey("kitaplar.id"))
    kullanici_id: Mapped[int] = mapped_column(ForeignKey("kullanicilar.id"))
    olusturma_zamani: Mapped[str]
    durum: Mapped[str] = mapped_column(default="bekliyor")

    kitap: Mapped["KitapDB"] = relationship(back_populates="rezervasyonlar")
    kullanici: Mapped["KullaniciDB"] = relationship(back_populates="rezervasyonlar")


Index(
    "ux_oduncler_aktif_nusha",
    OduncDB.nusha_id,
    unique=True,
    sqlite_where=(OduncDB.durum == "aktif"),
)
