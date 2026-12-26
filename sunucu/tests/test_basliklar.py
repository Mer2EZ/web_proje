"""Güvenlik başlıkları, istek gövdesi boyut sınırı (413) ve genel 500 işleyicisi testleri."""

import logging

from fastapi.testclient import TestClient

from app.ayarlar import get_ayarlar
from app.depo import KutuphaneServisi
from app.main import app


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


def test_govde_siniri_asimi_413(client, monkeypatch):
    monkeypatch.setattr(get_ayarlar(), "govde_boyutu_limiti_bayt", 50)

    buyuk_govde = "x" * 200
    cevap = client.post(
        "/auth/kayit",
        content=buyuk_govde,
        headers={"Content-Type": "application/json"},
    )
    assert cevap.status_code == 413
    assert "azami boyutu" in cevap.json()["detail"]
    # En dıştaki IstekGunlukMiddleware 413 cevabına da X-Request-Id ekler.
    assert "X-Request-Id" in cevap.headers


def test_genel_500_isleyici_traceback_sizdirmaz(
    test_db_session_fabrikasi, monkeypatch, caplog
):
    def _beklenmeyen_hata(*_args, **_kwargs):
        raise RuntimeError("gizli-veritabani-baglanti-detayi")

    monkeypatch.setattr(KutuphaneServisi, "kitap_listele", _beklenmeyen_hata)

    with TestClient(app, raise_server_exceptions=False) as istemci:
        with caplog.at_level(logging.ERROR, logger="kutuphane_sistemi"):
            cevap = istemci.get("/kitaplar")

    assert cevap.status_code == 500
    assert cevap.json() == {"detail": "Beklenmeyen bir hata oluştu"}
    assert "Traceback" not in cevap.text
    assert "gizli-veritabani-baglanti-detayi" not in cevap.text
    assert any(k.levelname == "ERROR" for k in caplog.records)
