from typing import Literal

from app.modeller import TemelSema


class KimlikMesaji(TemelSema):
    tip: Literal["kimlik"]
    token: str


class KitapGuncellendiMesaji(TemelSema):
    tip: Literal["kitap_guncellendi"]
    kitap_id: int
    musait_kopya: int


class HataMesaji(TemelSema):
    tip: Literal["hata"]
    mesaj: str
