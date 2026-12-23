"""WebSocket uç noktası testleri: kimlik doğrulama ve yayın davranışı."""

import pytest
from starlette.websockets import WebSocketDisconnect


def _yetkili_baslik(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _kitap_ve_nusha(client, kutuphaneci_token):
    kitap = client.post(
        "/kitaplar",
        json={
            "baslik": "WS Kitap",
            "yazar": "Yazar",
            "kategori": "Roman",
            "yayinYili": 2026,
            "isbn": "9780000000201",
            "rafKodu": "W-101",
        },
        headers=_yetkili_baslik(kutuphaneci_token),
    ).json()
    nusha = client.post(
        f"/kitaplar/{kitap['id']}/nushalar",
        json={"barkod": "BRK-WS"},
        headers=_yetkili_baslik(kutuphaneci_token),
    ).json()
    return kitap, nusha


def test_nusha_guncelleme_yayinlanir(client, kutuphaneci_token, uye_token, uye_id):
    kitap, nusha = _kitap_ve_nusha(client, kutuphaneci_token)

    with client.websocket_connect(f"/ws/kitaplar/{kitap['id']}") as ws:
        ws.send_json({"tip": "kimlik", "token": uye_token})

        cevap = client.post(
            "/oduncler",
            json={"nushaId": nusha["id"], "kullaniciId": uye_id},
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
