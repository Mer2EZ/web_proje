"""Kayıt/giriş rotaları, kullanıcı listesi, şifre sınırları ve JWT doğrulama testleri."""

from datetime import datetime, timedelta, timezone

import jwt

from app.ayarlar import get_ayarlar


def _yetkili_baslik(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_kok_rota_200(client):
    cevap = client.get("/")
    assert cevap.status_code == 200
    assert "mesaj" in cevap.json()


def test_kayit_basarili_201(client):
    cevap = client.post(
        "/auth/kayit",
        json={
            "kullaniciAdi": "aysenur",
            "eposta": "aysenur@ktu.edu.tr",
            "sifre": "gizli-sifre-1",
        },
    )
    assert cevap.status_code == 201
    kullanici = cevap.json()
    assert kullanici["kullaniciAdi"] == "aysenur"
    assert kullanici["rol"] == "uye"
    assert "sifre" not in kullanici
    assert "sifreOzeti" not in kullanici


def test_kayit_tekrar_kullanici_adi_409(client):
    veri = {
        "kullaniciAdi": "aysenur",
        "eposta": "aysenur@ktu.edu.tr",
        "sifre": "gizli-sifre-1",
    }
    assert client.post("/auth/kayit", json=veri).status_code == 201
    ikinci = client.post("/auth/kayit", json=veri)
    assert ikinci.status_code == 409
    assert "zaten kayıtlı" in ikinci.json()["detail"]


def test_kayit_sifre_uzunluk_sinirlari_422(client):
    kisa = client.post(
        "/auth/kayit",
        json={
            "kullaniciAdi": "kullanici_kisa",
            "eposta": "kisa@ktu.edu.tr",
            "sifre": "1234567",
        },
    )
    assert kisa.status_code == 422
    assert kisa.json()["detail"][0]["loc"] == ["body", "sifre"]

    # bcrypt 72 bayt üst sınırı Pydantic modelinde zorlanır.
    uzun = client.post(
        "/auth/kayit",
        json={
            "kullaniciAdi": "kullanici_uzun",
            "eposta": "uzun@ktu.edu.tr",
            "sifre": "a" * 73,
        },
    )
    assert uzun.status_code == 422
    assert uzun.json()["detail"][0]["loc"] == ["body", "sifre"]


def test_giris_basarili_token_doner(client):
    client.post(
        "/auth/kayit",
        json={
            "kullaniciAdi": "aysenur",
            "eposta": "aysenur@ktu.edu.tr",
            "sifre": "gizli-sifre-1",
        },
    )
    cevap = client.post(
        "/auth/token",
        data={"username": "aysenur", "password": "gizli-sifre-1"},
    )
    assert cevap.status_code == 200
    govde = cevap.json()
    assert govde["token_type"] == "bearer"
    assert isinstance(govde["access_token"], str) and govde["access_token"] != ""


def test_giris_yanlis_sifre_401(client):
    client.post(
        "/auth/kayit",
        json={
            "kullaniciAdi": "aysenur",
            "eposta": "aysenur@ktu.edu.tr",
            "sifre": "gizli-sifre-1",
        },
    )
    cevap = client.post(
        "/auth/token",
        data={"username": "aysenur", "password": "yanlis-sifre"},
    )
    assert cevap.status_code == 401


def test_kullanici_listeleme_kutuphaneci_200_sifre_sizmaz(
    client, kutuphaneci_token, uye_token
):
    cevap = client.get(
        "/auth/kullanicilar", headers=_yetkili_baslik(kutuphaneci_token)
    )
    assert cevap.status_code == 200
    kullanicilar = cevap.json()
    assert len(kullanicilar) >= 2
    for k in kullanicilar:
        assert "sifre" not in k
        assert "sifreOzeti" not in k
        assert "sifre_ozeti" not in k

    assert (
        client.get("/auth/kullanicilar", headers=_yetkili_baslik(uye_token)).status_code
        == 403
    )
    assert client.get("/auth/kullanicilar").status_code == 401


def test_korumali_rota_token_olmadan_401(client):
    assert client.get("/oduncler/benim").status_code == 401


def test_korumali_rota_gecersiz_token_401(client):
    cevap = client.get(
        "/oduncler/benim", headers={"Authorization": "Bearer gecersiz-bir-token"}
    )
    assert cevap.status_code == 401


def test_suresi_dolmus_ve_olmayan_kullanici_token_401(client, uye_id):
    ayarlar = get_ayarlar()
    gecmis = datetime.now(timezone.utc) - timedelta(minutes=5)
    suresi_dolmus_token = jwt.encode(
        {"sub": str(uye_id), "rol": "uye", "exp": gecmis},
        ayarlar.secret_key,
        algorithm=ayarlar.algorithm,
    )
    assert (
        client.get(
            "/oduncler/benim", headers=_yetkili_baslik(suresi_dolmus_token)
        ).status_code
        == 401
    )

    gelecek = datetime.now(timezone.utc) + timedelta(minutes=30)
    silinmis_kullanici_token = jwt.encode(
        {"sub": "99999", "rol": "uye", "exp": gelecek},
        ayarlar.secret_key,
        algorithm=ayarlar.algorithm,
    )
    assert (
        client.get(
            "/oduncler/benim", headers=_yetkili_baslik(silinmis_kullanici_token)
        ).status_code
        == 401
    )
