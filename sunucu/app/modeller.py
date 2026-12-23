from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class TemelSema(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


class KullaniciKayit(TemelSema):
    kullanici_adi: str = Field(min_length=3, max_length=50)
    eposta: str = Field(min_length=1)
    sifre: str = Field(min_length=8, max_length=72)


class Kullanici(TemelSema):
    id: int
    kullanici_adi: str
    eposta: str
    rol: Literal["uye", "kutuphaneci"]
    olusturma_zamani: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


NushaDurumu = Literal["rafta", "oduncte"]
OduncDurumu = Literal["aktif", "iade"]
RezervasyonDurumu = Literal["bekliyor", "iptal", "tamamlandi"]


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


class RezervasyonGirdi(TemelSema):
    kitap_id: int


class RezervasyonCikti(RezervasyonGirdi):
    id: int
    kullanici_id: int
    olusturma_zamani: str
    durum: RezervasyonDurumu
