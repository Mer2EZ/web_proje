from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.ayarlar import get_ayarlar
from app.govde_siniri import GovdeSiniriMiddleware
from app.gunluk import IstekGunlukMiddleware
from app.guvenlik_basliklari import GuvenlikBasliklariMiddleware
from app.hata_isleyici import genel_500_isleyici
from app.rotalar import auth, kitaplar, oduncler, rezervasyonlar
from app.veritabani import Base, engine
from app.ws.rotalar import ws_router


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(engine)
    yield


app = FastAPI(title="KTÜ Kütüphane Yönetim Sistemi", lifespan=lifespan)

ayarlar = get_ayarlar()

app.add_middleware(
    CORSMiddleware,
    allow_origins=ayarlar.cors_izinli_kokenler,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(IstekGunlukMiddleware)
app.add_middleware(GuvenlikBasliklariMiddleware)
app.add_middleware(GovdeSiniriMiddleware)

app.add_exception_handler(Exception, genel_500_isleyici)

app.include_router(auth.router)
app.include_router(kitaplar.router)
app.include_router(oduncler.router)
app.include_router(rezervasyonlar.router)
app.include_router(ws_router)


@app.get("/saglik", tags=["sistem"])
def saglik_kontrolu() -> dict[str, str]:
    return {"durum": "calisiyor"}
