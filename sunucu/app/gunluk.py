import json
import logging
import time
import uuid

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

_STANDART_LOG_ALANLARI = frozenset(
    logging.LogRecord(
        "", logging.INFO, "", 0, "", (), None
    ).__dict__.keys()
) | {"message", "asctime", "taskName"}


class JSONFormatter(logging.Formatter):
    def format(self, kayit: logging.LogRecord) -> str:
        satir: dict[str, object] = {
            "zaman": self.formatTime(kayit, "%Y-%m-%dT%H:%M:%S"),
            "seviye": kayit.levelname,
            "mesaj": kayit.getMessage(),
        }
        for anahtar, deger in kayit.__dict__.items():
            if anahtar not in _STANDART_LOG_ALANLARI:
                satir[anahtar] = deger
        return json.dumps(satir, ensure_ascii=False)


def gunlukleyiciyi_kur() -> logging.Logger:
    logger = logging.getLogger("kutuphane_sistemi")
    if not logger.handlers:
        isleyici = logging.StreamHandler()
        isleyici.setFormatter(JSONFormatter())
        logger.addHandler(isleyici)
        logger.setLevel(logging.INFO)
        logger.propagate = False
    return logger


logger = gunlukleyiciyi_kur()


class IstekGunlukMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        istek_id = request.headers.get("x-request-id", str(uuid.uuid4()))
        baslangic = time.perf_counter()

        cevap = await call_next(request)

        sure_ms = round((time.perf_counter() - baslangic) * 1000, 2)
        cevap.headers["X-Request-Id"] = istek_id

        alanlar = {
            "istek_id": istek_id,
            "yol": request.url.path,
            "metot": request.method,
            "durum_kodu": cevap.status_code,
            "sure_ms": sure_ms,
        }
        if cevap.status_code in (401, 403, 429):
            logger.warning(
                "guvenlik olayi",
                extra={**alanlar, "event": "guvenlik_olayi"},
            )
        else:
            logger.info("istek tamamlandi", extra=alanlar)

        return cevap
