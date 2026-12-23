from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app.ayarlar import get_ayarlar


class GovdeSiniriMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        ayarlar = get_ayarlar()
        icerik_uzunlugu = request.headers.get("content-length")
        if icerik_uzunlugu is not None and int(icerik_uzunlugu) > ayarlar.govde_boyutu_limiti_bayt:
            return JSONResponse(
                status_code=413,
                content={"detail": "İstek gövdesi izin verilen azami boyutu aşıyor"},
            )
        return await call_next(request)
