"""Sabit pencere hız sınırlayıcısının `/auth/token` uç noktasını sınırladığını doğrular."""

from app.hiz_siniri import hiz_siniri_deposu


def _yanlis_sifreyle_giris_dene(client):
    return client.post(
        "/auth/token",
        data={"username": "olmayan-kullanici", "password": "yanlis-sifre"},
    )


def test_hiz_siniri_asimi_429(client):
    hiz_siniri_deposu.clear()

    for _ in range(5):
        cevap = _yanlis_sifreyle_giris_dene(client)
        assert cevap.status_code == 401

    cevap = _yanlis_sifreyle_giris_dene(client)
    assert cevap.status_code == 429
    assert "Retry-After" in cevap.headers


def test_limit_altinda_hiz_siniri_devreye_girmez(client):
    hiz_siniri_deposu.clear()

    for _ in range(3):
        cevap = _yanlis_sifreyle_giris_dene(client)
        assert cevap.status_code == 401
