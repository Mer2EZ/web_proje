"""Ödünç alma, iade ve rezervasyon iş kuralları testleri."""


def _yetkili_baslik(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _kitap_ve_nusha_olustur(client, kutuphaneci_token, barkod="BRK-100"):
    kitap = client.post(
        "/kitaplar",
        json={
            "baslik": "Kürk Mantolu Madonna",
            "yazar": "Sabahattin Ali",
            "kategori": "Roman",
            "yayinYili": 1943,
            "isbn": "9789753638029",
            "rafKodu": "B-201",
        },
        headers=_yetkili_baslik(kutuphaneci_token),
    ).json()
    nusha = client.post(
        f"/kitaplar/{kitap['id']}/nushalar",
        json={"barkod": barkod},
        headers=_yetkili_baslik(kutuphaneci_token),
    ).json()
    return kitap, nusha


def test_odunc_basarili_ve_iade(client, kutuphaneci_token, uye_id):
    kitap, nusha = _kitap_ve_nusha_olustur(client, kutuphaneci_token)

    cevap = client.post(
        "/oduncler",
        json={"nushaId": nusha["id"], "kullaniciId": uye_id},
        headers=_yetkili_baslik(kutuphaneci_token),
    )
    assert cevap.status_code == 201
    odunc = cevap.json()
    assert odunc["durum"] == "aktif"

    nushalar = client.get(f"/kitaplar/{kitap['id']}/nushalar").json()
    assert nushalar[0]["durum"] == "oduncte"

    iade = client.post(
        f"/oduncler/{odunc['id']}/iade",
        headers=_yetkili_baslik(kutuphaneci_token),
    )
    assert iade.status_code == 200
    guncel_nushalar = client.get(f"/kitaplar/{kitap['id']}/nushalar").json()
    assert guncel_nushalar[0]["durum"] == "rafta"


def test_ayni_nusha_iki_kez_odunc_409(client, kutuphaneci_token, kutuphaneci_id, uye_id):
    _, nusha = _kitap_ve_nusha_olustur(client, kutuphaneci_token)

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


def test_olmayan_nusha_odunc_404(client, kutuphaneci_token, uye_id):
    cevap = client.post(
        "/oduncler",
        json={"nushaId": 999, "kullaniciId": uye_id},
        headers=_yetkili_baslik(kutuphaneci_token),
    )
    assert cevap.status_code == 404


def test_olmayan_kitap_rezervasyon_404(client, uye_token):
    cevap = client.post(
        "/rezervasyonlar",
        json={"kitapId": 999},
        headers=_yetkili_baslik(uye_token),
    )
    assert cevap.status_code == 404


def test_tokensiz_rezervasyon_401(client):
    cevap = client.post("/rezervasyonlar", json={"kitapId": 1})
    assert cevap.status_code == 401


def test_dorduncu_odunc_409(client, kutuphaneci_token, uye_id):
    kitap = client.post(
        "/kitaplar",
        json={
            "baslik": "Limit Kitap",
            "yazar": "Yazar",
            "kategori": "Roman",
            "yayinYili": 2026,
            "isbn": "9780000000501",
            "rafKodu": "L-101",
        },
        headers=_yetkili_baslik(kutuphaneci_token),
    ).json()

    nushalar = [
        client.post(
            f"/kitaplar/{kitap['id']}/nushalar",
            json={"barkod": f"BRK-LIM-{i}"},
            headers=_yetkili_baslik(kutuphaneci_token),
        ).json()
        for i in range(4)
    ]

    for i in range(3):
        c = client.post(
            "/oduncler",
            json={"nushaId": nushalar[i]["id"], "kullaniciId": uye_id},
            headers=_yetkili_baslik(kutuphaneci_token),
        )
        assert c.status_code == 201

    dorduncu = client.post(
        "/oduncler",
        json={"nushaId": nushalar[3]["id"], "kullaniciId": uye_id},
        headers=_yetkili_baslik(kutuphaneci_token),
    )
    assert dorduncu.status_code == 409


def test_rafta_nusha_varken_rezervasyon_409(client, kutuphaneci_token, uye_token):
    kitap, _ = _kitap_ve_nusha_olustur(client, kutuphaneci_token, barkod="BRK-REZ-1")
    cevap = client.post(
        "/rezervasyonlar",
        json={"kitapId": kitap["id"]},
        headers=_yetkili_baslik(uye_token),
    )
    assert cevap.status_code == 409


def test_ayni_kitap_ikinci_rezervasyon_409(client, kutuphaneci_token, kutuphaneci_id, uye_token):
    kitap, nusha = _kitap_ve_nusha_olustur(client, kutuphaneci_token, barkod="BRK-REZ-2")
    client.post(
        "/oduncler",
        json={"nushaId": nusha["id"], "kullaniciId": kutuphaneci_id},
        headers=_yetkili_baslik(kutuphaneci_token),
    )

    ilk = client.post(
        "/rezervasyonlar",
        json={"kitapId": kitap["id"]},
        headers=_yetkili_baslik(uye_token),
    )
    assert ilk.status_code == 201

    ikinci = client.post(
        "/rezervasyonlar",
        json={"kitapId": kitap["id"]},
        headers=_yetkili_baslik(uye_token),
    )
    assert ikinci.status_code == 409
