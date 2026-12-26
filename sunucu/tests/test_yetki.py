"""Rota x rol yetki matrisi testleri — 401 vs 403 ve sahiplik kontrolü."""

import pytest


def _yetkili_baslik(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _kitap_ve_nusha(
    client, kutuphaneci_token, isbn="9780000000101", barkod="BRK-Y1"
):
    kitap = client.post(
        "/kitaplar",
        json={
            "baslik": "Yetki Kitabı",
            "yazar": "Yazar",
            "kategori": "Roman",
            "yayinYili": 2020,
            "isbn": isbn,
            "rafKodu": "Y-101",
        },
        headers=_yetkili_baslik(kutuphaneci_token),
    ).json()
    nusha = client.post(
        f"/kitaplar/{kitap['id']}/nushalar",
        json={"barkod": barkod},
        headers=_yetkili_baslik(kutuphaneci_token),
    ).json()
    return kitap, nusha


def test_okuma_rotalari_token_gerektirmez(client, kutuphaneci_token):
    kitap, _ = _kitap_ve_nusha(client, kutuphaneci_token)
    assert client.get("/").status_code == 200
    assert client.get("/kitaplar").status_code == 200
    assert client.get("/kitaplar/kategoriler").status_code == 200
    assert client.get(f"/kitaplar/{kitap['id']}").status_code == 200
    assert client.get(f"/kitaplar/{kitap['id']}/nushalar").status_code == 200


@pytest.mark.parametrize(
    "metot,yol_sablonu,govde",
    [
        (
            "POST",
            "/kitaplar",
            {
                "baslik": "Deneme",
                "yazar": "Yazar",
                "kategori": "Roman",
                "yayinYili": 2020,
                "isbn": "9780000000199",
                "rafKodu": "Y-199",
            },
        ),
        (
            "PUT",
            "/kitaplar/{kitap_id}",
            {
                "baslik": "Güncel",
                "yazar": "Yazar",
                "kategori": "Roman",
                "yayinYili": 2021,
                "isbn": "9780000000101",
                "rafKodu": "Y-101",
            },
        ),
        ("DELETE", "/kitaplar/{kitap_id}", None),
        ("POST", "/kitaplar/{kitap_id}/nushalar", {"barkod": "BRK-YETKISIZ"}),
        (
            "PATCH",
            "/kitaplar/{kitap_id}/nushalar/{nusha_id}",
            {"durum": "kayip"},
        ),
        ("DELETE", "/kitaplar/{kitap_id}/nushalar/{nusha_id}", None),
        ("GET", "/oduncler", None),
        ("POST", "/oduncler", {"nushaId": 1, "kullaniciId": 1}),
        ("POST", "/oduncler/barkod", {"barkod": "BRK-Y1", "kullaniciId": 1}),
        ("POST", "/oduncler/{odunc_id}/iade", None),
        ("GET", "/rezervasyonlar", None),
        ("GET", "/auth/kullanicilar", None),
    ],
)
def test_kutuphaneci_rotalari_yetki_matrisi_401_ve_403(
    client, kutuphaneci_token, uye_token, uye_id, metot, yol_sablonu, govde
):
    kitap, nusha = _kitap_ve_nusha(client, kutuphaneci_token)
    odunc = client.post(
        "/oduncler",
        json={"nushaId": nusha["id"], "kullaniciId": uye_id},
        headers=_yetkili_baslik(kutuphaneci_token),
    ).json()

    yol = yol_sablonu.format(
        kitap_id=kitap["id"], nusha_id=nusha["id"], odunc_id=odunc["id"]
    )

    tokensiz = client.request(metot, yol, json=govde)
    assert tokensiz.status_code == 401

    uyeli = client.request(
        metot, yol, json=govde, headers=_yetkili_baslik(uye_token)
    )
    assert uyeli.status_code == 403


def test_baskasinin_rezervasyonunu_iptal_403(
    client, kutuphaneci_token, kutuphaneci_id, uye_token
):
    kitap, nusha = _kitap_ve_nusha(client, kutuphaneci_token)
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
        f"/rezervasyonlar/{rez['id']}", headers=_yetkili_baslik(kutuphaneci_token)
    )
    assert iptal.status_code == 403


def test_kendi_rezervasyonunu_iptal_204(
    client, kutuphaneci_token, kutuphaneci_id, uye_token
):
    kitap, nusha = _kitap_ve_nusha(
        client, kutuphaneci_token, isbn="9780000000103", barkod="BRK-Y2"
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


def test_odunclerim_filtre_ve_tum_oduncler_yetki(
    client, kutuphaneci_token, kutuphaneci_id, uye_token, uye_id
):
    _, n1 = _kitap_ve_nusha(
        client, kutuphaneci_token, isbn="9780000000104", barkod="BRK-Y3"
    )
    _, n2 = _kitap_ve_nusha(
        client, kutuphaneci_token, isbn="9780000000105", barkod="BRK-Y4"
    )

    client.post(
        "/oduncler",
        json={"nushaId": n1["id"], "kullaniciId": uye_id},
        headers=_yetkili_baslik(kutuphaneci_token),
    )
    client.post(
        "/oduncler",
        json={"nushaId": n2["id"], "kullaniciId": kutuphaneci_id},
        headers=_yetkili_baslik(kutuphaneci_token),
    )

    assert (
        len(
            client.get(
                "/oduncler/benim", headers=_yetkili_baslik(uye_token)
            ).json()
        )
        == 1
    )
    assert (
        len(
            client.get(
                "/oduncler", headers=_yetkili_baslik(kutuphaneci_token)
            ).json()
        )
        == 2
    )
    assert (
        client.get("/oduncler", headers=_yetkili_baslik(uye_token)).status_code
        == 403
    )
