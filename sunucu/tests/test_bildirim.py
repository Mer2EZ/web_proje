"""Arka plan bildirim görevi (`app/bildirim.py`) testleri."""

from app.ayarlar import get_ayarlar


def _yetkili_baslik(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _kitap_ve_nusha_olustur(client, kutuphaneci_token, isbn: str, barkod: str):
    kitap = client.post(
        "/kitaplar",
        json={
            "baslik": "Bildirim Kitap",
            "yazar": "Yazar",
            "kategori": "Roman",
            "yayinYili": 2026,
            "isbn": isbn,
            "rafKodu": "B-301",
        },
        headers=_yetkili_baslik(kutuphaneci_token),
    ).json()
    nusha = client.post(
        f"/kitaplar/{kitap['id']}/nushalar",
        json={"barkod": barkod},
        headers=_yetkili_baslik(kutuphaneci_token),
    ).json()
    return kitap, nusha


def test_odunc_olusturma_arka_plan_bildirim(
    client, kutuphaneci_token, uye_id, tmp_path
):
    _, nusha = _kitap_ve_nusha_olustur(
        client, kutuphaneci_token, isbn="9780000000301", barkod="BRK-BLD-1"
    )

    cevap = client.post(
        "/oduncler",
        json={"nushaId": nusha["id"], "kullaniciId": uye_id},
        headers=_yetkili_baslik(kutuphaneci_token),
    )
    assert cevap.status_code == 201
    odunc_id = cevap.json()["id"]

    bildirim_dizini = tmp_path / "bildirimler"
    assert get_ayarlar().bildirim_klasoru == str(bildirim_dizini)
    dosya_yolu = bildirim_dizini / f"odunc-{odunc_id}.txt"
    assert dosya_yolu.exists()
    assert f"Ödünç #{odunc_id}" in dosya_yolu.read_text(encoding="utf-8")


def test_barkodla_odunc_arka_plan_bildirim(
    client, kutuphaneci_token, uye_id, tmp_path
):
    _, nusha = _kitap_ve_nusha_olustur(
        client, kutuphaneci_token, isbn="9780000000302", barkod="BRK-BLD-2"
    )

    cevap = client.post(
        "/oduncler/barkod",
        json={"barkod": nusha["barkod"], "kullaniciId": uye_id},
        headers=_yetkili_baslik(kutuphaneci_token),
    )
    assert cevap.status_code == 201
    odunc_id = cevap.json()["id"]

    dosya_yolu = tmp_path / "bildirimler" / f"odunc-{odunc_id}.txt"
    assert dosya_yolu.exists()
    assert f"Ödünç #{odunc_id}" in dosya_yolu.read_text(encoding="utf-8")
