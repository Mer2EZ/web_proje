from pathlib import Path


def odunc_bildirimi_yaz(
    bildirim_klasoru: str,
    odunc_id: int,
    kullanici_id: int,
    nusha_id: int,
) -> None:
    klasor = Path(bildirim_klasoru)
    klasor.mkdir(parents=True, exist_ok=True)
    dosya = klasor / f"odunc-{odunc_id}.txt"
    dosya.write_text(
        f"Ödünç #{odunc_id} | Kullanıcı: {kullanici_id} | Nüsha: {nusha_id}\n",
        encoding="utf-8",
    )
