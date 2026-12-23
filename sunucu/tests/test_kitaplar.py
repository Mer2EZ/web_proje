"""Kitap rotaları, filtreleme, sayfalama ve cascade silme testleri."""


def _yetkili_baslik(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _kitap_olustur(client, kutuphaneci_token, **ek_alanlar):
    veri = {
        "baslik": "Suç ve Ceza",
        "yazar": "Dostoyevski",
        "kategori": "Roman",
        "yayinYili": 1866,
        "isbn": "9789750719387",
        "rafKodu": "A-101",
    }
    veri.update(ek_alanlar)
    return client.post(
        "/kitaplar", json=veri, headers=_yetkili_baslik(kutuphaneci_token)
    )


def test_kitap_olustur_listele(client, kutuphaneci_token):
    cevap = _kitap_olustur(client, kutuphaneci_token)
    assert cevap.status_code == 201
    olusturulan = cevap.json()
    assert olusturulan["id"] == 1
    assert olusturulan["baslik"] == "Suç ve Ceza"

    liste = client.get("/kitaplar")
    assert liste.status_code == 200
    assert len(liste.json()) == 1


def test_kitap_kategori_filtre(client, kutuphaneci_token):
    _kitap_olustur(client, kutuphaneci_token, baslik="Suç ve Ceza", kategori="Roman", isbn="9780000000001")
    _kitap_olustur(client, kutuphaneci_token, baslik="Sapiens", kategori="Tarih", isbn="9780000000002")

    cevap = client.get("/kitaplar", params={"kategori": "Tarih"})
    assert cevap.status_code == 200
    sonuc = cevap.json()
    assert len(sonuc) == 1
    assert sonuc[0]["kategori"] == "Tarih"


def test_kitap_bulunamadi_404(client):
    assert client.get("/kitaplar/999").status_code == 404


def test_kitap_guncelle_sil(client, kutuphaneci_token):
    kitap_id = _kitap_olustur(client, kutuphaneci_token).json()["id"]

    guncelleme = client.put(
        f"/kitaplar/{kitap_id}",
        json={
            "baslik": "Suç ve Ceza (Güncel)",
            "yazar": "Dostoyevski",
            "kategori": "Roman",
            "yayinYili": 1867,
            "isbn": "9789750719387",
            "rafKodu": "A-101",
        },
        headers=_yetkili_baslik(kutuphaneci_token),
    )
    assert guncelleme.status_code == 200
    assert guncelleme.json()["baslik"] == "Suç ve Ceza (Güncel)"

    silme = client.delete(
        f"/kitaplar/{kitap_id}", headers=_yetkili_baslik(kutuphaneci_token)
    )
    assert silme.status_code == 204
    assert client.get(f"/kitaplar/{kitap_id}").status_code == 404


def test_kitap_dogrulama_422(client, kutuphaneci_token):
    cevap = _kitap_olustur(client, kutuphaneci_token, yayinYili=-5)
    assert cevap.status_code == 422


def test_kitap_sayfalama(client, kutuphaneci_token):
    for sira in range(3):
        _kitap_olustur(
            client,
            kutuphaneci_token,
            baslik=f"Kitap {sira}",
            isbn=f"978000000000{sira}",
        )

    assert len(client.get("/kitaplar", params={"sayfa": 1, "boyut": 2}).json()) == 2
    assert len(client.get("/kitaplar", params={"sayfa": 2, "boyut": 2}).json()) == 1
    assert len(client.get("/kitaplar").json()) == 3


def test_kitap_sil_aktif_odunc_409(client, kutuphaneci_token, uye_id):
    kitap_id = _kitap_olustur(client, kutuphaneci_token).json()["id"]
    nusha = client.post(
        f"/kitaplar/{kitap_id}/nushalar",
        json={"barkod": "BRK-001"},
        headers=_yetkili_baslik(kutuphaneci_token),
    ).json()
    client.post(
        "/oduncler",
        json={"nushaId": nusha["id"], "kullaniciId": uye_id},
        headers=_yetkili_baslik(kutuphaneci_token),
    )

    silme = client.delete(
        f"/kitaplar/{kitap_id}", headers=_yetkili_baslik(kutuphaneci_token)
    )
    assert silme.status_code == 409
    assert client.get(f"/kitaplar/{kitap_id}").status_code == 200


def test_kitap_sil_cascade_204(client, kutuphaneci_token):
    kitap_id = _kitap_olustur(client, kutuphaneci_token).json()["id"]
    client.post(
        f"/kitaplar/{kitap_id}/nushalar",
        json={"barkod": "BRK-002"},
        headers=_yetkili_baslik(kutuphaneci_token),
    )

    silme = client.delete(
        f"/kitaplar/{kitap_id}", headers=_yetkili_baslik(kutuphaneci_token)
    )
    assert silme.status_code == 204
    assert client.get(f"/kitaplar/{kitap_id}/nushalar").status_code == 404
