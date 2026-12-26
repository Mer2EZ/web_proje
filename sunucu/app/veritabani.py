from collections.abc import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.ayarlar import get_ayarlar

def sqlite_yazma_kilidi_uygula(engine_nesnesi: Engine) -> None:
    """
    SQLite'ın her transaction'ı BEGIN IMMEDIATE ile başlatmasını sağlar.
    BEGIN IMMEDIATE ile transaction BAŞLAR BAŞLAMAZ bir yazma kilidi (RESERVED) alınır,
    aynı anda başka bir transaction'ın yazma NİYETİYLE başlaması engellenir
    (Koltuk rezervasyonu transaction'ı bu sayede güvenlidir).
    pysqlite'ın kendi örtük BEGIN'ini önce KAPATMAK gerekir, aksi hâlde bizim elle
    gönderdiğimiz BEGIN IMMEDIATE'le çakışır.
    """
    @event.listens_for(engine_nesnesi, "connect")
    def _pysqlite_otomatik_baslatmayi_kapat(dbapi_baglanti, _kayit):
        dbapi_baglanti.isolation_level = None

    @event.listens_for(engine_nesnesi, "begin")
    def _begin_immediate_gonder(baglanti):
        baglanti.exec_driver_sql("BEGIN IMMEDIATE")

"""Dosya yolu Ayarlar.veritabani_yolu'ndan okunur."""
engine = create_engine(f"sqlite:///{get_ayarlar().veritabani_yolu}", echo=False)
sqlite_yazma_kilidi_uygula(engine)

class Base(DeclarativeBase):
    """Tüm ORM modellerinin (KullaniciDB, KitapDB, OduncDB) miras aldığı taban sınıf."""

SessionLocal = sessionmaker(bind=engine)

def get_db() -> Generator[Session, None, None]:
    """Her istek için YENİ bir Session açar, istek bitince KAPATIR."""

    """
    'yield' dan ÖNCEKİ blok isteği İŞLEYEN koddan ÖNCE, 'finally' bloğu
    isteği İŞLEYEN kod bittikten SONRA (hata OLSA bile) çalışır.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
