import jwt
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from pydantic import ValidationError

from app.guvenlik import token_dogrula
from app.ws.mesajlar import KimlikMesaji
from app.ws.yonetici import yonetici

ws_router = APIRouter()


async def _kimlik_dogrulamasini_bekle(websocket: WebSocket) -> bool:
    try:
        ilk_mesaj = await websocket.receive_json()
        kimlik = KimlikMesaji.model_validate(ilk_mesaj)
        token_dogrula(kimlik.token)
    except WebSocketDisconnect:
        return False
    except (ValidationError, jwt.InvalidTokenError, KeyError, ValueError):
        await websocket.close(code=4401)
        return False
    return True


@ws_router.websocket("/ws/kitaplar/{kitap_id}")
async def kitap_websocket(websocket: WebSocket, kitap_id: int) -> None:
    await websocket.accept()
    if not await _kimlik_dogrulamasini_bekle(websocket):
        return

    yonetici.baglan(kitap_id, websocket)
    try:
        while True:
            await websocket.receive_json()
    except WebSocketDisconnect:
        yonetici.ayril(kitap_id, websocket)
