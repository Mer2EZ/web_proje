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


def test_ardisik_odunc_409_tek_kayit(
    client, kutuphaneci_token, kutuphaneci_id, uye_id
):
    kitap = client.post(
        "/kitaplar",
        json={
            "baslik": "Ardışık Testi",
            "yazar": "Yazar",
            "kategori": "Test",
            "yayinYili": 2026,
            "isbn": "9780000000998",
            "rafKodu": "T-000",
        },
        headers=_yetkili_baslik(kutuphaneci_token),
    ).json()
    nusha = client.post(
        f"/kitaplar/{kitap['id']}/nushalar",
        json={"barkod": "BRK-SEQ"},
        headers=_yetkili_baslik(kutuphaneci_token),
    ).json()

    ilk = client.post(
        "/oduncler",
        json={"nushaId": nusha["id"], "kullaniciId": uye_id},
        headers=_yetkili_baslik(kutuphaneci_token),
    )
    assert ilk.status_code == 201

    ikinci = client.post(
        "/oduncler",
        json={"nushaId": nusha["id"], "kullaniciId": kutuphaneci_id},
        headers=_yetkili_baslik(kutuphaneci_token),
    )
    assert ikinci.status_code == 409
    assert "Nüsha rafta değil" in ikinci.json()["detail"]

    oduncler = client.get(
        "/oduncler", headers=_yetkili_baslik(kutuphaneci_token)
    ).json()
    assert len(oduncler) == 1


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
            uye_1_id = uye_1.id
            kutuphaneci_id = kutuphaneci.id
            kutuphaneci_token = token_uret(kutuphaneci)
            db.close()

            kitap = istemci.post(
                "/kitaplar",
                json={
                    "baslik": "Yarış Testi",
                    "yazar": "Yazar",
                    "kategori": "Test",
                    "yayinYili": 2026,
                    "isbn": "9780000000999",
                    "rafKodu": "T-001",
                },
                headers=_yetkili_baslik(kutuphaneci_token),
            ).json()
            nusha = istemci.post(
                f"/kitaplar/{kitap['id']}/nushalar",
                json={"barkod": "BRK-RACE"},
                headers=_yetkili_baslik(kutuphaneci_token),
            ).json()

            def odunc_al(k_id: int):
                return istemci.post(
                    "/oduncler",
                    json={"nushaId": nusha["id"], "kullaniciId": k_id},
                    headers=_yetkili_baslik(kutuphaneci_token),
                )

            with ThreadPoolExecutor(max_workers=2) as havuz:
                g1 = havuz.submit(odunc_al, uye_1_id)
                g2 = havuz.submit(odunc_al, kutuphaneci_id)
                c1 = g1.result()
                c2 = g2.result()

            tum_oduncler = istemci.get(
                "/oduncler", headers=_yetkili_baslik(kutuphaneci_token)
            ).json()
    finally:
        app.dependency_overrides.pop(get_db, None)
        engine.dispose()

    assert sorted([c1.status_code, c2.status_code]) == [201, 409]
    assert len(tum_oduncler) == 1
