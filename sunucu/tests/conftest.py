"""Ortak pytest fixture'ları — her test temiz, :memory: bir SQLite veritabanıyla başlar."""

from datetime import datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.ayarlar import get_ayarlar
from app.guvenlik import sifre_ozetle, token_uret
from app.hiz_siniri import hiz_siniri_deposu
from app.main import app
from app.orm_modeller import KullaniciDB
from app.veritabani import Base, engine as uretim_engine, get_db, sqlite_yazma_kilidi_uygula


@pytest.fixture(scope="session", autouse=True)
def _uretim_veritabani_dosyasini_temizle():
    yield
    uretim_engine.dispose()
    db_yolu = Path("kutuphane.db")
    if db_yolu.exists():
        try:
            db_yolu.unlink()
        except PermissionError:
            pass


@pytest.fixture(autouse=True)
def _hiz_siniri_temizle():
    hiz_siniri_deposu.clear()


@pytest.fixture(autouse=True)
def _bildirim_klasorunu_izole_et(tmp_path, monkeypatch):
    """Testlerin çalıştırdığı arka plan bildirimlerinin proje kökündeki
    `bildirimler/` dizinine kalıcı dosya bırakmasını önler; her test kendi
    izole `tmp_path` alt dizinine yazar."""
    monkeypatch.setattr(
        get_ayarlar(), "bildirim_klasoru", str(tmp_path / "bildirimler")
    )


@pytest.fixture
def test_db_session_fabrikasi():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    sqlite_yazma_kilidi_uygula(engine)
    Base.metadata.create_all(engine)
    session_fabrikasi = sessionmaker(bind=engine)
    yield session_fabrikasi
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def client(test_db_session_fabrikasi):
    def get_db_gecersiz_kil():
        db = test_db_session_fabrikasi()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = get_db_gecersiz_kil
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def _tohum_kullanicilar(test_db_session_fabrikasi):
    db = test_db_session_fabrikasi()
    try:
        simdi = datetime.now().isoformat()
        kutuphaneci = KullaniciDB(
            kullanici_adi="kutuphaneci",
            eposta="kutuphaneci@ktu.edu.tr",
            sifre_ozeti=sifre_ozetle("kutuphaneci123"),
            rol="kutuphaneci",
            olusturma_zamani=simdi,
        )
        uye = KullaniciDB(
            kullanici_adi="uye1",
            eposta="uye1@ktu.edu.tr",
            sifre_ozeti=sifre_ozetle("uye123"),
            rol="uye",
            olusturma_zamani=simdi,
        )
        db.add_all([kutuphaneci, uye])
        db.commit()
        db.refresh(kutuphaneci)
        db.refresh(uye)
        return kutuphaneci, uye
    finally:
        db.close()


@pytest.fixture
def kutuphaneci_id(_tohum_kullanicilar):
    kutuphaneci, _ = _tohum_kullanicilar
    return kutuphaneci.id


@pytest.fixture
def uye_id(_tohum_kullanicilar):
    _, uye = _tohum_kullanicilar
    return uye.id


@pytest.fixture
def kutuphaneci_token(_tohum_kullanicilar):
    kutuphaneci, _ = _tohum_kullanicilar
    return token_uret(kutuphaneci)


@pytest.fixture
def uye_token(_tohum_kullanicilar):
    _, uye = _tohum_kullanicilar
    return token_uret(uye)
