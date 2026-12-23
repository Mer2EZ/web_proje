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
        },
        headers=_yetkili_baslik(kutuphaneci_token),
    ).json()
    nusha = client.post(
        f"/kitaplar/{kitap['id']}/nushalar",
        json={"barkod": barkod},
        headers=_yetkili_baslik(kutuphaneci_token),
    ).json()
    return kitap, nusha


def test_odunc_basarili_ve_iade(client, kutuphaneci_token, uye_token):
    kitap, nusha = _kitap_ve_nusha_olustur(client, kutuphaneci_token)

    cevap = client.post(
        "/oduncler",
        json={"nushaId": nusha["id"]},
        headers=_yetkili_baslik(uye_token),
    )
    assert cevap.status_code == 201
    odunc = cevap.json()
    assert odunc["durum"] == "aktif"

    nushalar = client.get(f"/kitaplar/{kitap['id']}/nushalar").json()
    assert nushalar[0]["durum"] == "odunc"

    iade = client.post(
        f"/oduncler/{odunc['id']}/iade",
        headers=_yetkili_baslik(kutuphaneci_token),
    )
    assert iade.status_code == 200
    guncel_nushalar = client.get(f"/kitaplar/{kitap['id']}/nushalar").json()
    assert guncel_nushalar[0]["durum"] == "rafta"


def test_ayni_nusha_iki_kez_odunc_409(client, kutuphaneci_token, uye_token):
    _, nusha = _kitap_ve_nusha_olustur(client, kutuphaneci_token)

    ilk = client.post(
        "/oduncler",
        json={"nushaId": nusha["id"]},
        headers=_yetkili_baslik(uye_token),
    )
    assert ilk.status_code == 201

    ikinci = client.post(
        "/oduncler",
        json={"nushaId": nusha["id"]},
        headers=_yetkili_baslik(kutuphaneci_token),
    )
    assert ikinci.status_code == 409


def test_olmayan_nusha_odunc_404(client, uye_token):
    cevap = client.post(
        "/oduncler",
        json={"nushaId": 999},
        headers=_yetkili_baslik(uye_token),
    )
    assert cevap.status_code == 404


def test_olmayan_kitap_rezervasyon_404(client, uye_token):
    cevap = client.post(
        "/rezervasyonlar",
        json={"kitapId": 999},
        headers=_yetkili_baslik(uye_token),
    )
    assert cevap.status_code == 404
