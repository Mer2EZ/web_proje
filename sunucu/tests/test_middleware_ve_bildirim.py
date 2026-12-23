"""Güvenlik başlıkları, CORS, istek kimliği/loglama ve arka plan bildirim testleri."""

import logging

import app.rotalar.oduncler as oduncler_modulu


def _yetkili_baslik(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_tum_guvenlik_basliklari_var(client):
    cevap = client.get("/kitaplar")
    assert cevap.status_code == 200
    b = cevap.headers
    assert b["content-security-policy"] == (
        "default-src 'self'; script-src 'self'; frame-ancestors 'none'"
    )
    assert b["x-content-type-options"] == "nosniff"
    assert b["x-frame-options"] == "DENY"
    assert b["referrer-policy"] == "strict-origin-when-cross-origin"
    assert b["permissions-policy"] == "geolocation=(), camera=(), microphone=()"
    assert b["strict-transport-security"] == "max-age=31536000"


def test_cors_izinli_origin(client):
    cevap = client.get("/kitaplar", headers={"Origin": "http://localhost:5173"})
    assert cevap.status_code == 200
    assert cevap.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_cors_izinsiz_origin(client):
    cevap = client.get("/kitaplar", headers={"Origin": "http://localhost:4000"})
    assert cevap.status_code == 200
    assert "access-control-allow-origin" not in cevap.headers


def test_istek_id_basligi_var(client):
    cevap = client.get("/kitaplar")
    assert cevap.status_code == 200
    assert "X-Request-Id" in cevap.headers
    assert len(cevap.headers["X-Request-Id"]) > 0


def test_log_hassas_veri_icermez(client, caplog):
    with caplog.at_level(logging.INFO, logger="kutuphane_sistemi"):
        cevap = client.post(
            "/auth/token",
            data={"username": "uye1", "password": "cok-gizli-sifrem"},
        )
    assert cevap.status_code == 401

    tum_alanlar = "\n".join(
        f"{kayit.getMessage()} {kayit.__dict__}" for kayit in caplog.records
    )
    assert "cok-gizli-sifrem" not in tum_alanlar
    assert "uye1" not in tum_alanlar

    guvenlik_olaylari = [
        k for k in caplog.records if getattr(k, "event", None) == "guvenlik_olayi"
    ]
    assert len(guvenlik_olaylari) >= 1


def test_odunc_olusturma_arka_plan_bildirim(
    client, kutuphaneci_token, uye_id, tmp_path, monkeypatch
):
    class _GeciciAyarlar:
        bildirim_klasoru = str(tmp_path)

    monkeypatch.setattr(oduncler_modulu, "get_ayarlar", lambda: _GeciciAyarlar())

    kitap = client.post(
        "/kitaplar",
        json={
            "baslik": "Bildirim Kitap",
            "yazar": "Yazar",
            "kategori": "Roman",
            "yayinYili": 2026,
            "isbn": "9780000000301",
            "rafKodu": "B-301",
        },
        headers=_yetkili_baslik(kutuphaneci_token),
    ).json()
    nusha = client.post(
        f"/kitaplar/{kitap['id']}/nushalar",
        json={"barkod": "BRK-BLD"},
        headers=_yetkili_baslik(kutuphaneci_token),
    ).json()

    cevap = client.post(
        "/oduncler",
        json={"nushaId": nusha["id"], "kullaniciId": uye_id},
        headers=_yetkili_baslik(kutuphaneci_token),
    )
    assert cevap.status_code == 201
    odunc_id = cevap.json()["id"]

    dosya_yolu = tmp_path / f"odunc-{odunc_id}.txt"
    assert dosya_yolu.exists()
    assert f"Ödünç #{odunc_id}" in dosya_yolu.read_text(encoding="utf-8")
