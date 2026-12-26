# Etkinlik başına aktif WebSocket bağlantılarını tutan bağlantı yöneticisi. TEK bir süreç içinde bellekte çalışı.

from fastapi import WebSocket


class BaglantiYoneticisi:
    # 'kitap_id -> o kitabı izleyen aktif WebSocket kümesi' eşlemesini tutar.
    def __init__(self) -> None:
        self._baglantilar: dict[int, set[WebSocket]] = {}

    def baglan(self, kitap_id: int, websocket: WebSocket) -> None:
        # Bağlantıyı kümeye ekler; çağrıldığında bağlantı ZATEN 'accept()' edilmiş OLMALIDIR.
        self._baglantilar.setdefault(kitap_id, set()).add(websocket)

    def ayril(self, kitap_id: int, websocket: WebSocket) -> None:
        """
        Bağlantıyı kümeden çıkarır; küme boş kalırsa sözlükten de
        silinir (bellekte sonsuza kadar biriken boş kümeler bırakmamak için).
        """
        kume = self._baglantilar.get(kitap_id)
        if kume is None:
            return
        kume.discard(websocket)
        if not kume:
            del self._baglantilar[kitap_id]

    async def yayinla(self, kitap_id: int, mesaj: dict) -> None:
        """
        O etkinliğin kümesindeki HER bağlantıya 'mesaj'ı gönderir.

        Kopuk bir bağlantıya gönderim BAŞARISIZ olursa (istemci zaten
        ayrılmış ama sunucu henüz 'WebSocketDisconnect'i YAKALAMAMIŞ
        olabilir) o bağlantı sessizce kümeden çıkarılır; yayın diğer
        bağlantılara ULAŞMAYA devam eder.
        """
        kume = self._baglantilar.get(kitap_id)
        if not kume:
            return
        kopuk_baglantilar: set[WebSocket] = set()
        for baglanti in kume:
            try:
                await baglanti.send_json(mesaj)
            except Exception: # noqa: BLE001 (herhangi bir gönderim hatası "kopuk" sayılır)
                kopuk_baglantilar.add(baglanti)
        for baglanti in kopuk_baglantilar:
            self.ayril(kitap_id, baglanti)

# Modül düzeyinde TEK bir örnek (singleton): hem app/ws/rotalar.py hem
# app/rotalar/oduncler.py bunu İÇE AKTARIR.
yonetici = BaglantiYoneticisi()
