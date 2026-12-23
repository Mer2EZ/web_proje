from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response


class GuvenlikBasliklariMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        cevap = await call_next(request)

        cevap.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; frame-ancestors 'none'"
        )
        cevap.headers["X-Content-Type-Options"] = "nosniff"
        cevap.headers["X-Frame-Options"] = "DENY"
        cevap.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        cevap.headers["Permissions-Policy"] = (
            "geolocation=(), camera=(), microphone=()"
        )
        cevap.headers["Strict-Transport-Security"] = "max-age=31536000"
        return cevap
