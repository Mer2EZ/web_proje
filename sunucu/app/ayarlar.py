from functools import lru_cache
from typing import Annotated

from pydantic import field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Ayarlar(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    cors_origins: Annotated[list[str], NoDecode] = ["http://localhost:5173"]
    ssl_keyfile: str | None = None
    ssl_certfile: str | None = None
    govde_boyutu_limiti_bayt: int = 1_000_000
    hiz_siniri_max_deneme: int = 5
    hiz_siniri_pencere_saniye: int = 60
    veritabani_yolu: str = "kutuphane.db"
    bildirim_klasoru: str = "bildirimler"

    @field_validator("cors_origins", mode="before")
    @classmethod
    def cors_origins_virgulle_ayir(cls, deger: str | list[str]) -> list[str]:
        if isinstance(deger, str):
            return [parca.strip() for parca in deger.split(",") if parca.strip()]
        return deger


@lru_cache
def get_ayarlar() -> Ayarlar:
    return Ayarlar()

