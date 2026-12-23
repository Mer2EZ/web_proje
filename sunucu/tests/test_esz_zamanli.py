"""Aynı nüshaya yapılan ödünç denemelerinin transaction/kilit korumasını test eder."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.guvenlik import sifre_ozetle, token_uret
from app.main import app
from app.orm_modeller import KullaniciDB
from app.veritabani import Base, get_db, sqlite_yazma_kilidi_uygula


def _yetkili_baslik(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_esz_zamanli_odunc_threading(tmp_path):
    db_yolu = tmp_path / "esz_zamanli_test.db"
    engine = create_engine(
        f"sqlite:///{db_yolu}",
        connect_args={"check_same_thread": False, "timeout": 30},
    )
    sqlite_yazma_kilidi_uygula(engine)
    Base.metadata.create_all(engine)
    session_fabrikasi = sessionmaker(bind=engine)

    def get_db_gecersiz_kil():
        db = session_fabrikasi()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = get_db_gecersiz_kil
    try:
        with TestClient(app) as istemci:
            db = session_fabrikasi()
            simdi = datetime.now().isoformat()
            uye_1 = KullaniciDB(
                kullanici_adi="uye_1",
                eposta="uye1@ktu.edu.tr",
                sifre_ozeti=sifre_ozetle("sifre123"),
                rol="uye",
                olusturma_zamani=simdi,
            )
            kutuphaneci = KullaniciDB(
                kullanici_adi="kutuphaneci_1",
                eposta="kutuphaneci1@ktu.edu.tr",
                sifre_ozeti=sifre_ozetle("sifre123"),
                rol="kutuphaneci",
                olusturma_zamani=simdi,
            )
            db.add_all([uye_1, kutuphaneci])
            db.commit()
            db.refresh(uye_1)
            db.refresh(kutuphaneci)
            token_1 = token_uret(uye_1)
            token_2 = token_uret(kutuphaneci)
            db.close()

            kitap = istemci.post(
                "/kitaplar",
                json={
                    "baslik": "Yarış Testi",
                    "yazar": "Yazar",
                    "kategori": "Test",
                    "yayinYili": 2026,
                    "isbn": "9780000000999",
                },
                headers=_yetkili_baslik(token_2),
            ).json()
            nusha = istemci.post(
                f"/kitaplar/{kitap['id']}/nushalar",
                json={"barkod": "BRK-RACE"},
                headers=_yetkili_baslik(token_2),
            ).json()

            def odunc_al(token: str):
                return istemci.post(
                    "/oduncler",
                    json={"nushaId": nusha["id"]},
                    headers=_yetkili_baslik(token),
                )

            with ThreadPoolExecutor(max_workers=2) as havuz:
                c1 = havuz.submit(odunc_al, token_1).result()
                c2 = havuz.submit(odunc_al, token_2).result()
    finally:
        app.dependency_overrides.pop(get_db, None)

    assert sorted([c1.status_code, c2.status_code]) == [201, 409]
