"""Kitap ve nüsha rotaları, arama, sıralama, sayfalama, benzersizlik ve cascade silme testleri."""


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


def test_kitap_olustur_listele_ve_nusha_sayaclari(client, kutuphaneci_token, uye_id):
    cevap = _kitap_olustur(client, kutuphaneci_token)
    assert cevap.status_code == 201
    olusturulan = cevap.json()
    assert olusturulan["id"] == 1
    assert olusturulan["baslik"] == "Suç ve Ceza"
    assert olusturulan["toplamNusha"] == 0
    assert olusturulan["raftaNusha"] == 0

    liste = client.get("/kitaplar")
    assert liste.status_code == 200
    assert len(liste.json()) == 1

    n1 = client.post(
        f"/kitaplar/{olusturulan['id']}/nushalar",
        json={"barkod": "BRK-SAY-1"},
        headers=_yetkili_baslik(kutuphaneci_token),
    ).json()
    client.post(
        f"/kitaplar/{olusturulan['id']}/nushalar",
        json={"barkod": "BRK-SAY-2"},
        headers=_yetkili_baslik(kutuphaneci_token),
    )

    detay = client.get(f"/kitaplar/{olusturulan['id']}").json()
    assert detay["toplamNusha"] == 2
    assert detay["raftaNusha"] == 2

    odunc = client.post(
        "/oduncler",
        json={"nushaId": n1["id"], "kullaniciId": uye_id},
        headers=_yetkili_baslik(kutuphaneci_token),
    ).json()
    detay_oduncte = client.get(f"/kitaplar/{olusturulan['id']}").json()
    assert detay_oduncte["toplamNusha"] == 2
    assert detay_oduncte["raftaNusha"] == 1

    client.post(
        f"/oduncler/{odunc['id']}/iade",
        headers=_yetkili_baslik(kutuphaneci_token),
    )
    detay_iade = client.get(f"/kitaplar/{olusturulan['id']}").json()
    assert detay_iade["toplamNusha"] == 2
    assert detay_iade["raftaNusha"] == 2


def test_kitap_kategori_filtre(client, kutuphaneci_token):
    assert client.get("/kitaplar/kategoriler").json() == []

    roman = _kitap_olustur(
        client,
        kutuphaneci_token,
        baslik="Suç ve Ceza",
        kategori="Roman",
        isbn="9780000000001",
    ).json()
    _kitap_olustur(
        client,
        kutuphaneci_token,
        baslik="Sapiens",
        kategori="Tarih",
        isbn="9780000000002",
    )
    _kitap_olustur(
        client,
        kutuphaneci_token,
        baslik="İnce Memed",
        kategori="Roman",
        isbn="9780000000003",
    )

    kategoriler = client.get("/kitaplar/kategoriler")
    assert kategoriler.status_code == 200
    assert kategoriler.json() == ["Roman", "Tarih"]

    cevap = client.get("/kitaplar", params={"kategori": "Tarih"})
    assert cevap.status_code == 200
    sonuc = cevap.json()
    assert len(sonuc) == 1
    assert sonuc[0]["kategori"] == "Tarih"

    # Bir kategorideki tüm kitaplar silinirse o kategori listeden düşer
    tarih_id = sonuc[0]["id"]
    client.delete(
        f"/kitaplar/{tarih_id}", headers=_yetkili_baslik(kutuphaneci_token)
    )
    assert client.get("/kitaplar/kategoriler").json() == ["Roman"]
    assert roman["kategori"] == "Roman"


def test_kitap_arama_q_parametresi(client, kutuphaneci_token):
    _kitap_olustur(
        client,
        kutuphaneci_token,
        baslik="Kürk Mantolu Madonna",
        yazar="Sabahattin Ali",
        kategori="Roman",
        isbn="9789753638029",
    )
    _kitap_olustur(
        client,
        kutuphaneci_token,
        baslik="Temiz Kod",
        yazar="Robert Martin",
        kategori="Yazılım",
        isbn="9780132350884",
    )

    # Başlıkta büyük/küçük harf duyarsız arama
    baslik_arama = client.get("/kitaplar", params={"q": "madonna"}).json()
    assert len(baslik_arama) == 1
    assert baslik_arama[0]["baslik"] == "Kürk Mantolu Madonna"

    # Yazarda arama
    yazar_arama = client.get("/kitaplar", params={"q": "martin"}).json()
    assert len(yazar_arama) == 1
    assert yazar_arama[0]["yazar"] == "Robert Martin"

    # ISBN'de arama
    isbn_arama = client.get("/kitaplar", params={"q": "0132350"}).json()
    assert len(isbn_arama) == 1
    assert isbn_arama[0]["isbn"] == "9780132350884"

    # Kategori + arama birlikte
    birlikte = client.get(
        "/kitaplar", params={"q": "madonna", "kategori": "Yazılım"}
    ).json()
    assert birlikte == []


def test_kitap_siralama(client, kutuphaneci_token):
    _kitap_olustur(
        client,
        kutuphaneci_token,
        baslik="Zaman Makinesi",
        yazar="Wells",
        yayinYili=1895,
        isbn="9780000000011",
    )
    _kitap_olustur(
        client,
        kutuphaneci_token,
        baslik="Algoritmalar",
        yazar="Cormen",
        yayinYili=2009,
        isbn="9780000000012",
    )
    _kitap_olustur(
        client,
        kutuphaneci_token,
        baslik="Bülbülü Öldürmek",
        yazar="Lee",
        yayinYili=1960,
        isbn="9780000000013",
    )

    basliga_gore = client.get("/kitaplar", params={"sirala": "baslik"}).json()
    assert [k["baslik"] for k in basliga_gore] == [
        "Algoritmalar",
        "Bülbülü Öldürmek",
        "Zaman Makinesi",
    ]

    yazara_gore = client.get("/kitaplar", params={"sirala": "yazar"}).json()
    assert [k["yazar"] for k in yazara_gore] == ["Cormen", "Lee", "Wells"]

    yila_gore = client.get("/kitaplar", params={"sirala": "yayin_yili"}).json()
    assert [k["yayinYili"] for k in yila_gore] == [1895, 1960, 2009]


def test_kitap_bulunamadi_404_tum_rotalar(client, kutuphaneci_token):
    assert client.get("/kitaplar/999").status_code == 404
    assert (
        client.put(
            "/kitaplar/999",
            json={
                "baslik": "Yok",
                "yazar": "Yok",
                "kategori": "Roman",
                "yayinYili": 2020,
                "isbn": "9780000000999",
                "rafKodu": "A-999",
            },
            headers=_yetkili_baslik(kutuphaneci_token),
        ).status_code
        == 404
    )
    assert (
        client.delete(
            "/kitaplar/999", headers=_yetkili_baslik(kutuphaneci_token)
        ).status_code
        == 404
    )
    assert client.get("/kitaplar/999/nushalar").status_code == 404
    assert (
        client.post(
            "/kitaplar/999/nushalar",
            json={"barkod": "BRK-YOK"},
            headers=_yetkili_baslik(kutuphaneci_token),
        ).status_code
        == 404
    )


def test_kitap_tekrar_isbn_409(client, kutuphaneci_token):
    ilk = _kitap_olustur(client, kutuphaneci_token, isbn="9780000000777")
    assert ilk.status_code == 201

    tekrar = _kitap_olustur(
        client, kutuphaneci_token, baslik="Başka Kitap", isbn="9780000000777"
    )
    assert tekrar.status_code == 409
    assert "ISBN zaten kayıtlı" in tekrar.json()["detail"]

    ikinci_id = _kitap_olustur(
        client, kutuphaneci_token, baslik="İkinci Kitap", isbn="9780000000888"
    ).json()["id"]
    cakisan_guncelleme = client.put(
        f"/kitaplar/{ikinci_id}",
        json={
            "baslik": "İkinci Kitap",
            "yazar": "Dostoyevski",
            "kategori": "Roman",
            "yayinYili": 1866,
            "isbn": "9780000000777",
            "rafKodu": "A-101",
        },
        headers=_yetkili_baslik(kutuphaneci_token),
    )
    assert cakisan_guncelleme.status_code == 409
    assert "ISBN zaten kayıtlı" in cakisan_guncelleme.json()["detail"]


def test_nusha_tekrar_barkod_409(client, kutuphaneci_token):
    kitap_id = _kitap_olustur(client, kutuphaneci_token).json()["id"]
    ilk = client.post(
        f"/kitaplar/{kitap_id}/nushalar",
        json={"barkod": "BRK-TEKIL"},
        headers=_yetkili_baslik(kutuphaneci_token),
    )
    assert ilk.status_code == 201

    tekrar = client.post(
        f"/kitaplar/{kitap_id}/nushalar",
        json={"barkod": "BRK-TEKIL"},
        headers=_yetkili_baslik(kutuphaneci_token),
    )
    assert tekrar.status_code == 409
    assert "barkod zaten kayıtlı" in tekrar.json()["detail"]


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
    detay = cevap.json()["detail"]
    assert detay[0]["loc"] == ["body", "yayinYili"]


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
    assert "Ödünçteki nüshalar iade edilmeden" in silme.json()["detail"]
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


def test_nusha_kayip_durumu_barkod_guncelleme_ve_silme(
    client, kutuphaneci_token, uye_id
):
    kitap_id = _kitap_olustur(
        client, kutuphaneci_token, isbn="9780000000950"
    ).json()["id"]
    nusha = client.post(
        f"/kitaplar/{kitap_id}/nushalar",
        json={"barkod": "BRK-KAYIP-1"},
        headers=_yetkili_baslik(kutuphaneci_token),
    ).json()

    # Kayıp olarak işaretleme: raftaNusha 0'a düşer ve ödünç verilemez.
    kayip_cevap = client.patch(
        f"/kitaplar/{kitap_id}/nushalar/{nusha['id']}",
        json={"durum": "kayip"},
        headers=_yetkili_baslik(kutuphaneci_token),
    )
    assert kayip_cevap.status_code == 200
    assert kayip_cevap.json()["durum"] == "kayip"
    assert client.get(f"/kitaplar/{kitap_id}").json()["raftaNusha"] == 0

    kayip_odunc = client.post(
        "/oduncler",
        json={"nushaId": nusha["id"], "kullaniciId": uye_id},
        headers=_yetkili_baslik(kutuphaneci_token),
    )
    assert kayip_odunc.status_code == 409
    assert "Nüsha rafta değil" in kayip_odunc.json()["detail"]

    # Tekrar rafa alma ve barkod güncelleme
    rafa_al = client.patch(
        f"/kitaplar/{kitap_id}/nushalar/{nusha['id']}",
        json={"durum": "rafta", "barkod": "BRK-KAYIP-YENI"},
        headers=_yetkili_baslik(kutuphaneci_token),
    )
    assert rafa_al.status_code == 200
    assert rafa_al.json()["durum"] == "rafta"
    assert rafa_al.json()["barkod"] == "BRK-KAYIP-YENI"

    # Ödünçteyken ne durumu değiştirilebilir ne de nüsha silinebilir (409).
    odunc = client.post(
        "/oduncler",
        json={"nushaId": nusha["id"], "kullaniciId": uye_id},
        headers=_yetkili_baslik(kutuphaneci_token),
    ).json()
    assert (
        client.patch(
            f"/kitaplar/{kitap_id}/nushalar/{nusha['id']}",
            json={"durum": "kayip"},
            headers=_yetkili_baslik(kutuphaneci_token),
        ).status_code
        == 409
    )
    assert (
        client.delete(
            f"/kitaplar/{kitap_id}/nushalar/{nusha['id']}",
            headers=_yetkili_baslik(kutuphaneci_token),
        ).status_code
        == 409
    )

    # İade edildikten sonra nüsha silinebilir (204).
    client.post(
        f"/oduncler/{odunc['id']}/iade",
        headers=_yetkili_baslik(kutuphaneci_token),
    )
    sil_cevap = client.delete(
        f"/kitaplar/{kitap_id}/nushalar/{nusha['id']}",
        headers=_yetkili_baslik(kutuphaneci_token),
    )
    assert sil_cevap.status_code == 204
    assert client.get(f"/kitaplar/{kitap_id}").json()["toplamNusha"] == 0
    assert (
        client.delete(
            f"/kitaplar/{kitap_id}/nushalar/{nusha['id']}",
            headers=_yetkili_baslik(kutuphaneci_token),
        ).status_code
        == 404
    )
