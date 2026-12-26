"""Kitap rezervasyonu oluşturma, listeleme, iptal ve yeniden rezervasyon iş kuralları testleri."""


def _yetkili_baslik(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _kitap_ve_nusha_olustur(
    client, kutuphaneci_token, isbn="9780000000701", barkod="BRK-REZ-1"
):
    kitap = client.post(
        "/kitaplar",
        json={
            "baslik": "Rezervasyon Kitabı",
            "yazar": "Sabahattin Ali",
            "kategori": "Roman",
            "yayinYili": 1943,
            "isbn": isbn,
            "rafKodu": "R-201",
        },
        headers=_yetkili_baslik(kutuphaneci_token),
    ).json()
    nusha = client.post(
        f"/kitaplar/{kitap['id']}/nushalar",
        json={"barkod": barkod},
        headers=_yetkili_baslik(kutuphaneci_token),
    ).json()
    return kitap, nusha


def test_rezervasyon_olustur_basarili_201(
    client, kutuphaneci_token, kutuphaneci_id, uye_token, uye_id
):
    kitap, nusha = _kitap_ve_nusha_olustur(client, kutuphaneci_token)
    client.post(
        "/oduncler",
        json={"nushaId": nusha["id"], "kullaniciId": kutuphaneci_id},
        headers=_yetkili_baslik(kutuphaneci_token),
    )

    cevap = client.post(
        "/rezervasyonlar",
        json={"kitapId": kitap["id"]},
        headers=_yetkili_baslik(uye_token),
    )
    assert cevap.status_code == 201
    rez = cevap.json()
    assert rez["kitapId"] == kitap["id"]
    assert rez["kullaniciId"] == uye_id
    assert rez["durum"] == "bekliyor"


def test_rafta_nusha_varken_rezervasyon_409(client, kutuphaneci_token, uye_token):
    kitap, _ = _kitap_ve_nusha_olustur(
        client, kutuphaneci_token, isbn="9780000000702", barkod="BRK-REZ-2"
    )
    cevap = client.post(
        "/rezervasyonlar",
        json={"kitapId": kitap["id"]},
        headers=_yetkili_baslik(uye_token),
    )
    assert cevap.status_code == 409
    assert "Rafta müsait nüsha varken" in cevap.json()["detail"]


def test_ayni_kitap_ikinci_rezervasyon_409(
    client, kutuphaneci_token, kutuphaneci_id, uye_token
):
    kitap, nusha = _kitap_ve_nusha_olustur(
        client, kutuphaneci_token, isbn="9780000000703", barkod="BRK-REZ-3"
    )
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
    assert "Zaten sıradasınız" in ikinci.json()["detail"]


def test_olmayan_kitap_rezervasyon_404(client, uye_token):
    cevap = client.post(
        "/rezervasyonlar",
        json={"kitapId": 999},
        headers=_yetkili_baslik(uye_token),
    )
    assert cevap.status_code == 404
    assert "Kitap bulunamadı" in cevap.json()["detail"]


def test_tokensiz_rezervasyon_401(client):
    cevap = client.post("/rezervasyonlar", json={"kitapId": 1})
    assert cevap.status_code == 401


def test_rezervasyon_iptal_204_ve_olmayan_404(
    client, kutuphaneci_token, kutuphaneci_id, uye_token
):
    kitap, nusha = _kitap_ve_nusha_olustur(
        client, kutuphaneci_token, isbn="9780000000704", barkod="BRK-REZ-4"
    )
    client.post(
        "/oduncler",
        json={"nushaId": nusha["id"], "kullaniciId": kutuphaneci_id},
        headers=_yetkili_baslik(kutuphaneci_token),
    )
    rez = client.post(
        "/rezervasyonlar",
        json={"kitapId": kitap["id"]},
        headers=_yetkili_baslik(uye_token),
    ).json()

    iptal = client.delete(
        f"/rezervasyonlar/{rez['id']}", headers=_yetkili_baslik(uye_token)
    )
    assert iptal.status_code == 204

    benim = client.get(
        "/rezervasyonlar/benim", headers=_yetkili_baslik(uye_token)
    ).json()
    assert benim[0]["durum"] == "iptal"

    olmayan = client.delete(
        "/rezervasyonlar/999", headers=_yetkili_baslik(uye_token)
    )
    assert olmayan.status_code == 404
    assert "Rezervasyon bulunamadı" in olmayan.json()["detail"]


def test_iptal_veya_tamamlanma_sonrasi_yeniden_rezervasyon_201(
    client, kutuphaneci_token, kutuphaneci_id, uye_token, uye_id
):
    kitap, nusha = _kitap_ve_nusha_olustur(
        client, kutuphaneci_token, isbn="9780000000705", barkod="BRK-REZ-5"
    )
    ilk_odunc = client.post(
        "/oduncler",
        json={"nushaId": nusha["id"], "kullaniciId": kutuphaneci_id},
        headers=_yetkili_baslik(kutuphaneci_token),
    ).json()

    # İptal edilen rezervasyon yeni bir 'bekliyor' kaydını engellemez.
    ilk_rez = client.post(
        "/rezervasyonlar",
        json={"kitapId": kitap["id"]},
        headers=_yetkili_baslik(uye_token),
    ).json()
    assert (
        client.delete(
            f"/rezervasyonlar/{ilk_rez['id']}", headers=_yetkili_baslik(uye_token)
        ).status_code
        == 204
    )

    ikinci_rez = client.post(
        "/rezervasyonlar",
        json={"kitapId": kitap["id"]},
        headers=_yetkili_baslik(uye_token),
    )
    assert ikinci_rez.status_code == 201

    # Tamamlanan rezervasyon da ileride aynı kitabın tekrar rezerve edilmesini engellemez.
    client.post(
        f"/oduncler/{ilk_odunc['id']}/iade",
        headers=_yetkili_baslik(kutuphaneci_token),
    )
    uye_odunc = client.post(
        "/oduncler",
        json={"nushaId": nusha["id"], "kullaniciId": uye_id},
        headers=_yetkili_baslik(kutuphaneci_token),
    ).json()
    client.post(
        f"/oduncler/{uye_odunc['id']}/iade",
        headers=_yetkili_baslik(kutuphaneci_token),
    )
    client.post(
        "/oduncler",
        json={"nushaId": nusha["id"], "kullaniciId": kutuphaneci_id},
        headers=_yetkili_baslik(kutuphaneci_token),
    )

    ucuncu_rez = client.post(
        "/rezervasyonlar",
        json={"kitapId": kitap["id"]},
        headers=_yetkili_baslik(uye_token),
    )
    assert ucuncu_rez.status_code == 201


def test_rezervasyon_listeleme_benim_ve_tumu(
    client, kutuphaneci_token, kutuphaneci_id, uye_token
):
    kitap_1, nusha_1 = _kitap_ve_nusha_olustur(
        client, kutuphaneci_token, isbn="9780000000706", barkod="BRK-REZ-6"
    )
    kitap_2, nusha_2 = _kitap_ve_nusha_olustur(
        client, kutuphaneci_token, isbn="9780000000707", barkod="BRK-REZ-7"
    )
    client.post(
        "/oduncler",
        json={"nushaId": nusha_1["id"], "kullaniciId": kutuphaneci_id},
        headers=_yetkili_baslik(kutuphaneci_token),
    )
    client.post(
        "/oduncler",
        json={"nushaId": nusha_2["id"], "kullaniciId": kutuphaneci_id},
        headers=_yetkili_baslik(kutuphaneci_token),
    )

    client.post(
        "/auth/kayit",
        json={
            "kullaniciAdi": "uye2",
            "eposta": "uye2@ktu.edu.tr",
            "sifre": "gizli-sifre-2",
        },
    )
    uye2_token = client.post(
        "/auth/token", data={"username": "uye2", "password": "gizli-sifre-2"}
    ).json()["access_token"]

    client.post(
        "/rezervasyonlar",
        json={"kitapId": kitap_1["id"]},
        headers=_yetkili_baslik(uye_token),
    )
    client.post(
        "/rezervasyonlar",
        json={"kitapId": kitap_2["id"]},
        headers=_yetkili_baslik(uye2_token),
    )

    uye1_liste = client.get(
        "/rezervasyonlar/benim", headers=_yetkili_baslik(uye_token)
    )
    assert uye1_liste.status_code == 200
    assert len(uye1_liste.json()) == 1
    assert uye1_liste.json()[0]["kitapId"] == kitap_1["id"]

    tum_liste = client.get(
        "/rezervasyonlar", headers=_yetkili_baslik(kutuphaneci_token)
    )
    assert tum_liste.status_code == 200
    assert len(tum_liste.json()) == 2

    assert (
        client.get("/rezervasyonlar", headers=_yetkili_baslik(uye_token)).status_code
        == 403
    )
    assert client.get("/rezervasyonlar").status_code == 401
    assert client.get("/rezervasyonlar/benim").status_code == 401


def test_iade_sonrasi_siradaki_rezervasyon_hazir_olur(
    client, kutuphaneci_token, kutuphaneci_id, uye_token, uye_id
):
    kitap, nusha = _kitap_ve_nusha_olustur(
        client, kutuphaneci_token, isbn="9780000000708", barkod="BRK-REZ-8"
    )
    odunc = client.post(
        "/oduncler",
        json={"nushaId": nusha["id"], "kullaniciId": kutuphaneci_id},
        headers=_yetkili_baslik(kutuphaneci_token),
    ).json()

    client.post(
        "/auth/kayit",
        json={
            "kullaniciAdi": "uye_siradaki_2",
            "eposta": "uye_s2@ktu.edu.tr",
            "sifre": "gizli-sifre-2",
        },
    )
    uye2_token = client.post(
        "/auth/token",
        data={"username": "uye_siradaki_2", "password": "gizli-sifre-2"},
    ).json()["access_token"]

    # Sıraya önce uye1, sonra uye_siradaki_2 girer.
    rez_1 = client.post(
        "/rezervasyonlar",
        json={"kitapId": kitap["id"]},
        headers=_yetkili_baslik(uye_token),
    ).json()
    rez_2 = client.post(
        "/rezervasyonlar",
        json={"kitapId": kitap["id"]},
        headers=_yetkili_baslik(uye2_token),
    ).json()

    # Kitap iade edildiğinde yalnızca ilk sıradaki (rez_1) 'hazir' olur.
    client.post(
        f"/oduncler/{odunc['id']}/iade",
        headers=_yetkili_baslik(kutuphaneci_token),
    )

    tum_rez = client.get(
        "/rezervasyonlar", headers=_yetkili_baslik(kutuphaneci_token)
    ).json()
    durumlar = {r["id"]: r["durum"] for r in tum_rez}
    assert durumlar[rez_1["id"]] == "hazir"
    assert durumlar[rez_2["id"]] == "bekliyor"

    # Kitap uye1'e ödünç verildiğinde 'hazir' rezervasyon 'tamamlandi' olur.
    client.post(
        "/oduncler",
        json={"nushaId": nusha["id"], "kullaniciId": uye_id},
        headers=_yetkili_baslik(kutuphaneci_token),
    )
    guncel_rez = client.get(
        "/rezervasyonlar/benim", headers=_yetkili_baslik(uye_token)
    ).json()
    assert guncel_rez[0]["durum"] == "tamamlandi"
