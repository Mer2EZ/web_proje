"""Uygulama giriş noktası — FastAPI nesnesini oluşturur, router'ları bağlar."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import orm_modeller  # noqa: F401  (ORM modellerinin Base'e kaydı için)
from app.ayarlar import get_ayarlar
from app.govde_siniri import GovdeSiniriMiddleware
from app.gunluk import IstekGunlukMiddleware
from app.guvenlik_basliklari import GuvenlikBasliklariMiddleware
from app.hata_isleyici import genel_500_isleyici
from app.rotalar import auth, kitaplar, oduncler, rezervasyonlar
from app.veritabani import Base, engine
from app.ws.rotalar import ws_router

app = FastAPI(
    title="KTÜ Kütüphane Yönetim Sistemi API",
    version="0.1.0",
)

"""
Uygulama BAŞLARKEN, henüz YOKSA, tüm ORM modellerinin tablolarını kutuphane.db
dosyasında oluşturur. Bu çağrı MEVCUT bir tabloyu ASLA GÜNCELLEMEZ — bir sütun
eklerseniz create_all bunu MEVCUT tabloya yansıtmaz (gerçek bir projede şema
değişiklikleri [migration] aracıyla sürüm sürüm kaydedilir; bu ders bu aracı KULLANMAZ).
"""
Base.metadata.create_all(engine)

"""
Tarayıcı, Vite geliştirme sunucusunun (http://localhost:5173) origin'inden
bu API'nin (8000) origin'ine fetch attığında varsayılan olarak cevabı JS
koduna okutturmaz (aynı-origin politikası). CORSMiddleware, sunucunun
cevaplarına "bu cevabı şu origin'ler okuyabilir" başlığını (ve gerektiğinde
preflight OPTIONS cevabını) ekler. allow_origins ARTIK '.env'deki
ayarlar.cors_origins'den okunur — "*" (herkese izin) üretim ortamında güvenlik
riski taşır, bu yüzden yalnızca AÇIKÇA izin verilen adresler eklenir.
Starlette'te SON eklenen middleware çalışma zamanında EN DIŞTADIR;
bu middleware İLK eklenir, yani EN İÇTE (router'a en yakın) kalır
(middleware sırasının tam gerekçesi aşağıdaki üç bağlamada).
"""
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_ayarlar().cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

"""
CORS'tan DAHA DIŞTA eklenir: bu sayede güvenlik başlıkları yalnızca
BAŞARILI CORS isteklerine değil, TÜM cevaplara (CORS reddi dahil)
uygulanır.
"""
app.add_middleware(GuvenlikBasliklariMiddleware)
"""
GuvenlikBasliklari'ndan DAHA DIŞTA eklenir: aşırı büyük bir gövde mümkün
olduğunca erken (gövde henüz okunmadan) reddedilmelidir; bu sıralama, o
reddin (413 cevabı) de GuvenlikBasliklari katmanından geçerek güvenlik
başlıklarını almasını sağlar.
"""
app.add_middleware(GovdeSiniriMiddleware)
"""
SON eklenir; Starlette'te SON eklenen middleware çalışma zamanında EN
DIŞTADIR — böylece hangi sebeple reddedilirse reddedilsin (gövde çok
büyük, hız sınırı aşıldı, CORS reddi, normal bir hata) HER istek bir
istek kimliği alır ve günlüğe yazılır; bu katman dışarıdaysa hiçbir
istek "kayıt dışı" kalmaz.
"""
app.add_middleware(IstekGunlukMiddleware)

"""
Beklenmeyen HERHANGİ bir istisna artık ham bir Traceback SIZDIRMAZ
FastAPI'nin KENDİ HTTPException/doğrulama işleyicileri
(401/403/404/409/422) BU işleyiciden ETKİLENMEZ, yalnızca
hiçbir yerde yakalanmamış BEKLENMEYEN istisnalar buraya düşer. Bu kayıt
middleware yığınından BAĞIMSIZ, ayrı bir mekanizmadır (istisna işleme);
ürettiği '500' cevabı yine de yukarıdaki middleware katmanlarından
geçerek (GuvenlikBasliklari ve İstekGunluk dahil) istemciye ulaşır.
"""
app.add_exception_handler(Exception, genel_500_isleyici)


@app.get("/")
def kok_rota() -> dict[str, str]:
    return {"mesaj": "KTÜ Kütüphane Yönetim Sistemi API'sine hoş geldiniz"}


app.include_router(auth.router)
app.include_router(kitaplar.router)
app.include_router(oduncler.router)
app.include_router(rezervasyonlar.router)
app.include_router(ws_router)
