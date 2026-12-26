"""
Pydantic Modelleri
Tüm modeller ortak bir KamelModel taban sınıfından türer: Python
tarafında alan adları snake_case yazılır, ama JSON'a
serileştirilirken/JSON'dan okunurken camelCase takma adlar (alias)
kullanılır.
"""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class TemelSema(BaseModel):
    # snake_case Python alanlarını camelCase JSON'a bağlayan taban sınıf.
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


class KullaniciKayit(TemelSema):
    """
    'POST /auth/kayit' gövdesi — şifre burada YALNIZCA bu istekte GEÇİCİ
    olarak var olur, hiçbir yerde düz metin SAKLANMAZ.

    'sifre' alanının üst sınırı (72) KEYFİ DEĞİLDİR: 'bcrypt' girdinin
    yalnızca ilk 72 baytını dikkate alır. Bu sınırın Pydantic düzeyinde de
    ZORLANMASI, sessizce kesilen bir şifreyle kullanıcıyı YANILTMAZ.
    """
    kullanici_adi: str = Field(min_length=3, max_length=50)
    eposta: str = Field(min_length=1)
    sifre: str = Field(min_length=8, max_length=72)


class Kullanici(TemelSema):
    """
    Sunucunun döndürdüğü kullanıcı nesnesi — 'sifreOzeti' alanı ASLA
    yer ALMAZ, sunucu bu alanı hiçbir cevapta döndürmez.
    """
    id: int
    kullanici_adi: str
    eposta: str
    rol: Literal["uye", "kutuphaneci"]
    olusturma_zamani: str


class Token(BaseModel):
    """
    'POST /auth/token' cevabı — 'KamelModel'DEN TÜREMEZ: OAuth2/RFC 6749
    standardının ve '/docs'un Authorize butonunun BEKLEDİĞİ 'access_token'/
    'token_type' alan adlarını (snake_case) AYNEN kullanır; projenin
    camelCase kararının bilinçli, TEK istisnasıdır.
    """
    access_token: str
    token_type: str = "bearer"


NushaDurumu = Literal["rafta", "oduncte", "kayip"]
OduncDurumu = Literal["aktif", "iade"]
RezervasyonDurumu = Literal["bekliyor", "hazir", "iptal", "tamamlandi"]


class KitapOlustur(TemelSema):
    baslik: str = Field(min_length=1, max_length=200)
    yazar: str = Field(min_length=1, max_length=150)
    isbn: str = Field(min_length=1, max_length=20)
    yayin_yili: int = Field(gt=0)
    kategori: str = Field(min_length=1, max_length=80)
    raf_kodu: str = Field(min_length=1, max_length=20)


class Kitap(KitapOlustur):
    id: int
    toplam_nusha: int = 0
    rafta_nusha: int = 0


class NushaOlustur(TemelSema):
    barkod: str = Field(min_length=1, max_length=50)


class NushaGuncelle(TemelSema):
    barkod: str | None = Field(default=None, min_length=1, max_length=50)
    durum: Literal["rafta", "kayip"] | None = None


class Nusha(NushaOlustur):
    id: int
    kitap_id: int
    durum: NushaDurumu


class OduncGirdi(TemelSema):
    nusha_id: int
    kullanici_id: int


class BarkodOduncGirdi(TemelSema):
    barkod: str = Field(min_length=1)
    kullanici_id: int


class OduncCikti(OduncGirdi):
    id: int
    alis_tarihi: str
    son_iade_tarihi: str
    iade_tarihi: str | None = None
    durum: OduncDurumu
    uzatildi: bool = False


class RezervasyonGirdi(TemelSema):
    kitap_id: int


class RezervasyonCikti(RezervasyonGirdi):
    id: int
    kullanici_id: int
    olusturma_zamani: str
    durum: RezervasyonDurumu
