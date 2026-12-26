"""
FastAPI WebSocket uç noktaları:
1) `/ws/kitaplar/{kitap_id}` — kitap başına canlı nüsha durumu yayını
2) `/ws/bildirimler` — giriş yapmış üyeye özel canlı rezervasyon (`hazir`) bildirimi
"""

import jwt
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from pydantic import ValidationError

from app.guvenlik import token_dogrula
from app.ws.mesajlar import KimlikMesaji
from app.ws.yonetici import yonetici

ws_router = APIRouter()


async def _kimlik_dogrulamasini_bekle(websocket: WebSocket) -> int | None:
    """
    Bağlantı 'accept()' edildikten hemen sonra İLK mesajı bekler; mesaj
    '{"tip": "kimlik", "token": "..."}' biçiminde ve JWT geçerli ise
    kullanıcının sayısal kimliğini ('sub') döner. Aksi halde bağlantıyı
    '4401' koduyla kapatıp 'None' döner.
    """
    try:
        ilk_mesaj = await websocket.receive_json()
        kimlik = KimlikMesaji.model_validate(ilk_mesaj)
        yuk = token_dogrula(kimlik.token)
        return int(yuk["sub"])
    except WebSocketDisconnect:
        return None
    except (ValidationError, jwt.InvalidTokenError, KeyError, ValueError, TypeError):
        await websocket.close(code=4401)
        return None


@ws_router.websocket("/ws/kitaplar/{kitap_id}")
async def kitap_websocket(websocket: WebSocket, kitap_id: int) -> None:
    await websocket.accept()
    if await _kimlik_dogrulamasini_bekle(websocket) is None:
        return

    yonetici.baglan(kitap_id, websocket)
    try:
        while True:
            await websocket.receive_json()
    except WebSocketDisconnect:
        yonetici.ayril(kitap_id, websocket)


@ws_router.websocket("/ws/bildirimler")
async def bildirim_websocket(websocket: WebSocket) -> None:
    await websocket.accept()
    kullanici_id = await _kimlik_dogrulamasini_bekle(websocket)
    if kullanici_id is None:
        return

    yonetici.kullanici_baglan(kullanici_id, websocket)
    try:
        while True:
            await websocket.receive_json()
    except WebSocketDisconnect:
        yonetici.kullanici_ayril(kullanici_id, websocket)
