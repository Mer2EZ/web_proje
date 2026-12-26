"""
Sahte bildirim gönderici: gerçek bir e-posta sağlayıcısı YOKTUR.

Bir ağ gecikmesini 'asyncio.sleep' ile SİMÜLE edip 'bildirimler/' klasörüne
bir metin dosyası yazar; bu, 'BackgroundTasks'ın "cevap ÖNCE döner, İŞ
SONRA çalışır" davranışını KANITLAMAK için yeterlidir.
"""

import asyncio
from pathlib import Path


async def odunc_bildirimi_yaz(
    bildirim_klasoru: str,
    odunc_id: int,
    kullanici_id: int,
    nusha_id: int,
) -> None:
    """
    'asyncio.sleep(2)' GERÇEK bir ağ beklemesini, 'time.sleep'ten
    FARKLI olarak, olay döngüsünü BLOKE ETMEDEN simüle eder; bu, "await
    BLOKE ETMEZ" konusunun arka plan görevleri bağlamında İKİNCİ bir somut
    örneğidir. Gecikmeden sonra 'klasor' dizinine (yoksa oluşturularak)
    'odunc-{odunc_id}.txt' adında bir dosya yazar.
    """
    await asyncio.sleep(2)
    klasor = Path(bildirim_klasoru)
    klasor.mkdir(parents=True, exist_ok=True)
    dosya = klasor / f"odunc-{odunc_id}.txt"
    dosya.write_text(
        f"Ödünç #{odunc_id} | Kullanıcı: {kullanici_id} | Nüsha: {nusha_id}\n",
        encoding="utf-8",
    )
