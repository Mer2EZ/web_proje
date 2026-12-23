"""Kayıt/giriş rotaları ve korumalı rotaların temel 401 davranışı için testler."""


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
    assert client.post("/auth/kayit", json=veri).status_code == 409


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


def test_korumali_rota_token_olmadan_401(client):
    assert client.get("/oduncler/benim").status_code == 401


def test_korumali_rota_gecersiz_token_401(client):
    cevap = client.get(
        "/oduncler/benim", headers={"Authorization": "Bearer gecersiz-bir-token"}
    )
    assert cevap.status_code == 401
