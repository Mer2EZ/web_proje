"""WebSocket uç noktası testleri: kimlik doğrulama, yayın ve kanal izolasyonu."""

import pytest
from starlette.websockets import WebSocketDisconnect


def _yetkili_baslik(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _kitap_ve_nusha(
    client, kutuphaneci_token, isbn="9780000000201", barkod="BRK-WS"
):
    kitap = client.post(
        "/kitaplar",
        json={
            "baslik": "WS Kitap",
            "yazar": "Yazar",
            "kategori": "Roman",
            "yayinYili": 2026,
            "isbn": isbn,
            "rafKodu": "W-101",
        },
        headers=_yetkili_baslik(kutuphaneci_token),
    ).json()
    nusha = client.post(
        f"/kitaplar/{kitap['id']}/nushalar",
        json={"barkod": barkod},
        headers=_yetkili_baslik(kutuphaneci_token),
    ).json()
    return kitap, nusha


def test_nusha_odunc_ve_iade_guncellemesi_yayinlanir(
    client, kutuphaneci_token, uye_token, uye_id
):
    kitap, nusha = _kitap_ve_nusha(client, kutuphaneci_token)

    with client.websocket_connect(f"/ws/kitaplar/{kitap['id']}") as ws:
        ws.send_json({"tip": "kimlik", "token": uye_token})

        odunc_cevap = client.post(
            "/oduncler",
            json={"nushaId": nusha["id"], "kullaniciId": uye_id},
            headers=_yetkili_baslik(kutuphaneci_token),
        )
        assert odunc_cevap.status_code == 201
        odunc_mesaj = ws.receive_json()

        iade_cevap = client.post(
            f"/oduncler/{odunc_cevap.json()['id']}/iade",
            headers=_yetkili_baslik(kutuphaneci_token),
        )
        assert iade_cevap.status_code == 200
        iade_mesaj = ws.receive_json()

    assert odunc_mesaj == {
        "tip": "nusha_guncellendi",
        "nushaId": nusha["id"],
        "durum": "oduncte",
    }
    assert iade_mesaj == {
        "tip": "nusha_guncellendi",
        "nushaId": nusha["id"],
        "durum": "rafta",
    }


def test_barkodla_odunc_ws_yayinlanir(
    client, kutuphaneci_token, uye_token, uye_id
):
    kitap, nusha = _kitap_ve_nusha(
        client, kutuphaneci_token, isbn="9780000000202", barkod="BRK-WS-BARKOD"
    )

    with client.websocket_connect(f"/ws/kitaplar/{kitap['id']}") as ws:
        ws.send_json({"tip": "kimlik", "token": uye_token})

        cevap = client.post(
            "/oduncler/barkod",
            json={"barkod": "BRK-WS-BARKOD", "kullaniciId": uye_id},
            headers=_yetkili_baslik(kutuphaneci_token),
        )
        assert cevap.status_code == 201
        mesaj = ws.receive_json()

    assert mesaj == {
        "tip": "nusha_guncellendi",
        "nushaId": nusha["id"],
        "durum": "oduncte",
    }


def test_gecersiz_token_baglanti_red(client, kutuphaneci_token):
    kitap, _ = _kitap_ve_nusha(client, kutuphaneci_token)

    with client.websocket_connect(f"/ws/kitaplar/{kitap['id']}") as ws:
        ws.send_json({"tip": "kimlik", "token": "gecersiz-bir-token"})
        with pytest.raises(WebSocketDisconnect) as hata:
            ws.receive_json()

    assert hata.value.code == 4401


def test_hatali_kimlik_mesaji_semasi_baglanti_red(client, kutuphaneci_token):
    kitap, _ = _kitap_ve_nusha(
        client, kutuphaneci_token, isbn="9780000000203", barkod="BRK-WS-SEMA"
    )

    with client.websocket_connect(f"/ws/kitaplar/{kitap['id']}") as ws:
        ws.send_json({"tip": "merhaba"})
        with pytest.raises(WebSocketDisconnect) as hata:
            ws.receive_json()

    assert hata.value.code == 4401


def test_farkli_kitap_kanali_izolasyonu(
    client, kutuphaneci_token, uye_token, uye_id
):
    kitap_1, nusha_1 = _kitap_ve_nusha(
        client, kutuphaneci_token, isbn="9780000000204", barkod="BRK-WS-IZO-1"
    )
    _, nusha_2 = _kitap_ve_nusha(
        client, kutuphaneci_token, isbn="9780000000205", barkod="BRK-WS-IZO-2"
    )

    with client.websocket_connect(f"/ws/kitaplar/{kitap_1['id']}") as ws:
        ws.send_json({"tip": "kimlik", "token": uye_token})

        # Başka bir kitabın nüshası ödünç verildiğinde kitap_1 kanalına mesaj düşmez.
        assert (
            client.post(
                "/oduncler",
                json={"nushaId": nusha_2["id"], "kullaniciId": uye_id},
                headers=_yetkili_baslik(kutuphaneci_token),
            ).status_code
            == 201
        )
        # Ardından kitap_1 nüshası güncellendiğinde ilk alınan mesaj kitap_1'e aittir.
        assert (
            client.post(
                "/oduncler",
                json={"nushaId": nusha_1["id"], "kullaniciId": uye_id},
                headers=_yetkili_baslik(kutuphaneci_token),
            ).status_code
            == 201
        )
        mesaj = ws.receive_json()

    assert mesaj["nushaId"] == nusha_1["id"]


def test_iade_sonrasi_siradaki_uyeye_ws_rezervasyon_hazir_bildirimi(
    client, kutuphaneci_token, kutuphaneci_id, uye_token
):
    kitap, nusha = _kitap_ve_nusha(
        client, kutuphaneci_token, isbn="9780000000206", barkod="BRK-WS-REZ"
    )
    odunc = client.post(
        "/oduncler",
        json={"nushaId": nusha["id"], "kullaniciId": kutuphaneci_id},
        headers=_yetkili_baslik(kutuphaneci_token),
    ).json()
    rez = client.post(
        "/rezervasyonlar",
        json={"kitapId": kitap["id"]},
        headers=_yetkili_baslik(uye_token),
    ).json()

    with client.websocket_connect("/ws/bildirimler") as ws:
        ws.send_json({"tip": "kimlik", "token": uye_token})

        iade = client.post(
            f"/oduncler/{odunc['id']}/iade",
            headers=_yetkili_baslik(kutuphaneci_token),
        )
        assert iade.status_code == 200
        bildirim = ws.receive_json()

    assert bildirim == {
        "tip": "rezervasyon_hazir",
        "rezervasyonId": rez["id"],
        "kitapId": kitap["id"],
        "kitapBaslik": kitap["baslik"],
    }


def test_bildirim_ws_gecersiz_token_red(client):
    with client.websocket_connect("/ws/bildirimler") as ws:
        ws.send_json({"tip": "kimlik", "token": "gecersiz-token"})
        with pytest.raises(WebSocketDisconnect) as hata:
            ws.receive_json()

    assert hata.value.code == 4401
