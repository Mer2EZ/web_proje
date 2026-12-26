"""Ödünç verme, barkodla ödünç, kısmi UNIQUE indeks, iade ve otomatik rezervasyon tamamlama testleri."""


def _yetkili_baslik(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _kitap_ve_nusha_olustur(
    client, kutuphaneci_token, isbn="9789753638029", barkod="BRK-100"
):
    kitap = client.post(
        "/kitaplar",
        json={
            "baslik": "Kürk Mantolu Madonna",
            "yazar": "Sabahattin Ali",
            "kategori": "Roman",
            "yayinYili": 1943,
            "isbn": isbn,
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
    assert odunc["alisTarihi"] != ""
    assert odunc["sonIadeTarihi"] > odunc["alisTarihi"]
    assert odunc["iadeTarihi"] is None

    nushalar = client.get(f"/kitaplar/{kitap['id']}/nushalar").json()
    assert nushalar[0]["durum"] == "oduncte"

    iade = client.post(
        f"/oduncler/{odunc['id']}/iade",
        headers=_yetkili_baslik(kutuphaneci_token),
    )
    assert iade.status_code == 200
    iade_verisi = iade.json()
    assert iade_verisi["durum"] == "iade"
    assert iade_verisi["iadeTarihi"] is not None

    # İade edilen kayıt silinmez, denetim izi olarak saklanır.
    saklanan = client.get(
        f"/oduncler/{odunc['id']}", headers=_yetkili_baslik(kutuphaneci_token)
    )
    assert saklanan.status_code == 200
    assert saklanan.json()["durum"] == "iade"

    guncel_nushalar = client.get(f"/kitaplar/{kitap['id']}/nushalar").json()
    assert guncel_nushalar[0]["durum"] == "rafta"


def test_iade_sonrasi_ayni_nusha_tekrar_odunc_201(
    client, kutuphaneci_token, kutuphaneci_id, uye_id
):
    """Kısmi UNIQUE indeks (`ux_oduncler_aktif_nusha`) iade edilmiş geçmiş
    kayıtlar varken aynı nüshanın yeniden ödünç verilmesine izin verir."""
    _, nusha = _kitap_ve_nusha_olustur(
        client, kutuphaneci_token, isbn="9780000000601", barkod="BRK-TEKRAR"
    )

    ilk = client.post(
        "/oduncler",
        json={"nushaId": nusha["id"], "kullaniciId": uye_id},
        headers=_yetkili_baslik(kutuphaneci_token),
    )
    assert ilk.status_code == 201

    iade = client.post(
        f"/oduncler/{ilk.json()['id']}/iade",
        headers=_yetkili_baslik(kutuphaneci_token),
    )
    assert iade.status_code == 200

    ikinci = client.post(
        "/oduncler",
        json={"nushaId": nusha["id"], "kullaniciId": kutuphaneci_id},
        headers=_yetkili_baslik(kutuphaneci_token),
    )
    assert ikinci.status_code == 201
    assert ikinci.json()["durum"] == "aktif"

    tum_oduncler = client.get(
        "/oduncler", headers=_yetkili_baslik(kutuphaneci_token)
    ).json()
    nusha_oduncleri = [o for o in tum_oduncler if o["nushaId"] == nusha["id"]]
    assert len(nusha_oduncleri) == 2
    assert sorted(o["durum"] for o in nusha_oduncleri) == ["aktif", "iade"]


def test_ayni_nusha_iki_kez_odunc_409(
    client, kutuphaneci_token, kutuphaneci_id, uye_id
):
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
    assert "Nüsha rafta değil" in ikinci.json()["detail"]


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
    assert "Ödünç limiti dolu" in dorduncu.json()["detail"]


def test_barkod_ile_odunc_basarili_ve_hatalar(
    client, kutuphaneci_token, kutuphaneci_id, uye_id
):
    kitap, nusha = _kitap_ve_nusha_olustur(
        client, kutuphaneci_token, isbn="9780000000602", barkod="BRK-HIZLI-1"
    )

    basarili = client.post(
        "/oduncler/barkod",
        json={"barkod": "BRK-HIZLI-1", "kullaniciId": uye_id},
        headers=_yetkili_baslik(kutuphaneci_token),
    )
    assert basarili.status_code == 201
    assert basarili.json()["nushaId"] == nusha["id"]
    assert (
        client.get(f"/kitaplar/{kitap['id']}/nushalar").json()[0]["durum"]
        == "oduncte"
    )

    tekrar = client.post(
        "/oduncler/barkod",
        json={"barkod": "BRK-HIZLI-1", "kullaniciId": kutuphaneci_id},
        headers=_yetkili_baslik(kutuphaneci_token),
    )
    assert tekrar.status_code == 409
    assert "Nüsha rafta değil" in tekrar.json()["detail"]

    olmayan = client.post(
        "/oduncler/barkod",
        json={"barkod": "OLMAYAN-BARKOD", "kullaniciId": uye_id},
        headers=_yetkili_baslik(kutuphaneci_token),
    )
    assert olmayan.status_code == 404
    assert "Nüsha bulunamadı" in olmayan.json()["detail"]


def test_olmayan_nusha_ve_kullanici_odunc_404(client, kutuphaneci_token, uye_id):
    olmayan_nusha = client.post(
        "/oduncler",
        json={"nushaId": 999, "kullaniciId": uye_id},
        headers=_yetkili_baslik(kutuphaneci_token),
    )
    assert olmayan_nusha.status_code == 404
    assert "Nüsha bulunamadı" in olmayan_nusha.json()["detail"]

    _, nusha = _kitap_ve_nusha_olustur(
        client, kutuphaneci_token, isbn="9780000000603", barkod="BRK-KUL-404"
    )
    olmayan_kullanici = client.post(
        "/oduncler",
        json={"nushaId": nusha["id"], "kullaniciId": 9999},
        headers=_yetkili_baslik(kutuphaneci_token),
    )
    assert olmayan_kullanici.status_code == 404
    assert "Kullanıcı bulunamadı" in olmayan_kullanici.json()["detail"]


def test_tekrar_iade_409_ve_olmayan_iade_404(client, kutuphaneci_token, uye_id):
    _, nusha = _kitap_ve_nusha_olustur(
        client, kutuphaneci_token, isbn="9780000000604", barkod="BRK-IADE-409"
    )
    odunc = client.post(
        "/oduncler",
        json={"nushaId": nusha["id"], "kullaniciId": uye_id},
        headers=_yetkili_baslik(kutuphaneci_token),
    ).json()

    assert (
        client.post(
            f"/oduncler/{odunc['id']}/iade",
            headers=_yetkili_baslik(kutuphaneci_token),
        ).status_code
        == 200
    )

    ikinci_iade = client.post(
        f"/oduncler/{odunc['id']}/iade",
        headers=_yetkili_baslik(kutuphaneci_token),
    )
    assert ikinci_iade.status_code == 409
    assert "zaten iade edilmiş" in ikinci_iade.json()["detail"]

    olmayan_iade = client.post(
        "/oduncler/999/iade",
        headers=_yetkili_baslik(kutuphaneci_token),
    )
    assert olmayan_iade.status_code == 404
    assert "Ödünç kaydı bulunamadı" in olmayan_iade.json()["detail"]


def test_odunc_detay_sahibi_ve_kutuphaneci_200_olmayan_404(
    client, kutuphaneci_token, uye_token, uye_id
):
    _, nusha = _kitap_ve_nusha_olustur(
        client, kutuphaneci_token, isbn="9780000000605", barkod="BRK-DETAY"
    )
    odunc = client.post(
        "/oduncler",
        json={"nushaId": nusha["id"], "kullaniciId": uye_id},
        headers=_yetkili_baslik(kutuphaneci_token),
    ).json()

    sahip_cevap = client.get(
        f"/oduncler/{odunc['id']}", headers=_yetkili_baslik(uye_token)
    )
    assert sahip_cevap.status_code == 200
    assert sahip_cevap.json()["id"] == odunc["id"]

    kutuphaneci_cevap = client.get(
        f"/oduncler/{odunc['id']}", headers=_yetkili_baslik(kutuphaneci_token)
    )
    assert kutuphaneci_cevap.status_code == 200

    olmayan = client.get(
        "/oduncler/999", headers=_yetkili_baslik(kutuphaneci_token)
    )
    assert olmayan.status_code == 404


def test_odunc_verilince_bekleyen_rezervasyon_tamamlanir(
    client, kutuphaneci_token, kutuphaneci_id, uye_token, uye_id
):
    # 1) Normal POST /oduncler akışıyla rezervasyonun tamamlanması
    kitap_1, nusha_1 = _kitap_ve_nusha_olustur(
        client, kutuphaneci_token, isbn="9780000000606", barkod="BRK-REZ-TAM-1"
    )
    ilk_odunc = client.post(
        "/oduncler",
        json={"nushaId": nusha_1["id"], "kullaniciId": kutuphaneci_id},
        headers=_yetkili_baslik(kutuphaneci_token),
    ).json()

    rez_1 = client.post(
        "/rezervasyonlar",
        json={"kitapId": kitap_1["id"]},
        headers=_yetkili_baslik(uye_token),
    ).json()
    assert rez_1["durum"] == "bekliyor"

    client.post(
        f"/oduncler/{ilk_odunc['id']}/iade",
        headers=_yetkili_baslik(kutuphaneci_token),
    )
    client.post(
        "/oduncler",
        json={"nushaId": nusha_1["id"], "kullaniciId": uye_id},
        headers=_yetkili_baslik(kutuphaneci_token),
    )

    benim_rez = client.get(
        "/rezervasyonlar/benim", headers=_yetkili_baslik(uye_token)
    ).json()
    assert benim_rez[0]["durum"] == "tamamlandi"

    # 2) POST /oduncler/barkod akışıyla da bekleyen rezervasyonun tamamlanması
    kitap_2, nusha_2 = _kitap_ve_nusha_olustur(
        client, kutuphaneci_token, isbn="9780000000607", barkod="BRK-REZ-TAM-2"
    )
    ikinci_odunc = client.post(
        "/oduncler",
        json={"nushaId": nusha_2["id"], "kullaniciId": kutuphaneci_id},
        headers=_yetkili_baslik(kutuphaneci_token),
    ).json()
    rez_2 = client.post(
        "/rezervasyonlar",
        json={"kitapId": kitap_2["id"]},
        headers=_yetkili_baslik(uye_token),
    ).json()
    assert rez_2["durum"] == "bekliyor"

    client.post(
        f"/oduncler/{ikinci_odunc['id']}/iade",
        headers=_yetkili_baslik(kutuphaneci_token),
    )
    client.post(
        "/oduncler/barkod",
        json={"barkod": "BRK-REZ-TAM-2", "kullaniciId": uye_id},
        headers=_yetkili_baslik(kutuphaneci_token),
    )

    benim_rez_guncel = client.get(
        "/rezervasyonlar/benim", headers=_yetkili_baslik(uye_token)
    ).json()
    rez_2_durum = next(r["durum"] for r in benim_rez_guncel if r["id"] == rez_2["id"])
    assert rez_2_durum == "tamamlandi"
