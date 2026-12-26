"""İstek kimliği (X-Request-Id) ve yapılandırılmış günlükleme testleri."""

import logging


def test_istek_id_basligi_var_ve_korunur(client):
    cevap = client.get("/kitaplar")
    assert cevap.status_code == 200
    assert "X-Request-Id" in cevap.headers
    assert len(cevap.headers["X-Request-Id"]) > 0

    ozel_id = "test-istek-kimligi-123"
    cevap_ozel = client.get("/kitaplar", headers={"X-Request-Id": ozel_id})
    assert cevap_ozel.headers["X-Request-Id"] == ozel_id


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
