"""IDOR, XSS, SQLi ve sorgu parametresi sertleştirme testleri."""


def _yetkili_baslik(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_idor_baskasinin_oduncu_403(client, kutuphaneci_token, uye_id):
    kitap = client.post(
        "/kitaplar",
        json={
            "baslik": "IDOR Kitap",
            "yazar": "Yazar",
            "kategori": "Roman",
            "yayinYili": 2026,
            "isbn": "9780000000401",
            "rafKodu": "I-101",
        },
        headers=_yetkili_baslik(kutuphaneci_token),
    ).json()
    nusha = client.post(
        f"/kitaplar/{kitap['id']}/nushalar",
        json={"barkod": "BRK-IDOR"},
        headers=_yetkili_baslik(kutuphaneci_token),
    ).json()
    odunc = client.post(
        "/oduncler",
        json={"nushaId": nusha["id"], "kullaniciId": uye_id},
        headers=_yetkili_baslik(kutuphaneci_token),
    ).json()

    client.post(
        "/auth/kayit",
        json={
            "kullaniciAdi": "saldirgan",
            "eposta": "saldirgan@ktu.edu.tr",
            "sifre": "saldirgan-sifre",
        },
    )
    saldirgan_token = client.post(
        "/auth/token",
        data={"username": "saldirgan", "password": "saldirgan-sifre"},
    ).json()["access_token"]

    cevap = client.get(
        f"/oduncler/{odunc['id']}", headers=_yetkili_baslik(saldirgan_token)
    )
    assert cevap.status_code == 403
    assert "kullaniciId" not in cevap.json()


def test_xss_payload_duz_saklanir_ve_doner(client, kutuphaneci_token):
    payload = "<img src=x onerror=alert(1)>"
    client.post(
        "/kitaplar",
        json={
            "baslik": payload,
            "yazar": "Yazar",
            "kategori": "Roman",
            "yayinYili": 2026,
            "isbn": "9780000000402",
            "rafKodu": "I-102",
        },
        headers=_yetkili_baslik(kutuphaneci_token),
    )

    cevap = client.get("/kitaplar")
    assert cevap.status_code == 200
    assert payload in [k["baslik"] for k in cevap.json()]


def test_sqli_payload_veri_sizdirmaz(client, kutuphaneci_token):
    for i, kategori in enumerate(("Roman", "Tarih")):
        client.post(
            "/kitaplar",
            json={
                "baslik": f"Kitap {i}",
                "yazar": "Yazar",
                "kategori": kategori,
                "yayinYili": 2026,
                "isbn": f"978000000041{i}",
                "rafKodu": f"I-11{i}",
            },
            headers=_yetkili_baslik(kutuphaneci_token),
        )

    cevap_kategori = client.get(
        "/kitaplar", params={"kategori": "Roman' OR '1'='1"}
    )
    assert cevap_kategori.status_code == 200
    assert cevap_kategori.json() == []

    cevap_arama = client.get("/kitaplar", params={"q": "' OR 1=1 --"})
    assert cevap_arama.status_code == 200
    assert cevap_arama.json() == []


def test_boyut_siniri_asimi_422(client):
    assert client.get("/kitaplar", params={"boyut": 1000}).status_code == 422


def test_arama_uzunluk_siniri_asimi_422(client):
    cevap = client.get("/kitaplar", params={"q": "a" * 101})
    assert cevap.status_code == 422
    assert cevap.json()["detail"][0]["loc"] == ["query", "q"]


def test_siralama_beyaz_liste_disi_422(client):
    assert client.get("/kitaplar", params={"sirala": "parola"}).status_code == 422
