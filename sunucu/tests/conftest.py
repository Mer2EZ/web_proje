"""Ortak pytest fixture'ları — her test temiz, :memory: bir SQLite veritabanıyla başlar."""

from datetime import datetime
import os
from pathlib import Path
import sys

SUNUCU_DIZINI = Path(__file__).resolve().parent.parent
if str(SUNUCU_DIZINI) not in sys.path:
    sys.path.insert(0, str(SUNUCU_DIZINI))

# CI veya .env olmayan ortamlarda da testlerin doğrudan çalışabilmesi için varsayılan anahtar
os.environ.setdefault("SECRET_KEY", "pytest-gecici-gizli-anahtar-0123456789")

_VARSAYILAN_DB_YOLLARI = (
    Path("kutuphane.db").resolve(),
    (SUNUCU_DIZINI / "kutuphane.db").resolve(),
)
_ONCEDEN_VAR_OLAN_DBLER = {p for p in _VARSAYILAN_DB_YOLLARI if p.exists()}

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app.ayarlar import get_ayarlar  # noqa: E402
from app.guvenlik import sifre_ozetle, token_uret  # noqa: E402
from app.hiz_siniri import hiz_siniri_deposu  # noqa: E402
from app.main import app  # noqa: E402
from app.orm_modeller import KullaniciDB  # noqa: E402
from app.veritabani import (  # noqa: E402
    Base,
    engine as uretim_engine,
    get_db,
    sqlite_yazma_kilidi_uygula,
)


@pytest.fixture(scope="session", autouse=True)
def _uretim_veritabani_dosyasini_temizle():
    """Testlerden önce mevcut olmayan, yalnızca `app.main` import yan etkisiyle
    oluşan boş `kutuphane.db` dosyasını oturum sonunda temizler; geliştiricinin
    önceden tohumladığı veritabanına dokunmaz."""
    yield
    uretim_engine.dispose()
    for db_yolu in set(_VARSAYILAN_DB_YOLLARI):
        if db_yolu not in _ONCEDEN_VAR_OLAN_DBLER and db_yolu.exists():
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
