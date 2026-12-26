"""Kitap ve kullanıcı başına aktif WebSocket bağlantılarını tutan bağlantı yöneticisi."""

from fastapi import WebSocket


class BaglantiYoneticisi:
    def __init__(self) -> None:
        self._baglantilar: dict[int, set[WebSocket]] = {}
        self._kullanici_baglantilari: dict[int, set[WebSocket]] = {}

    def baglan(self, kitap_id: int, websocket: WebSocket) -> None:
        self._baglantilar.setdefault(kitap_id, set()).add(websocket)

    def ayril(self, kitap_id: int, websocket: WebSocket) -> None:
        kume = self._baglantilar.get(kitap_id)
        if kume is None:
            return
        kume.discard(websocket)
        if not kume:
            del self._baglantilar[kitap_id]

    async def yayinla(self, kitap_id: int, mesaj: dict) -> None:
        kume = self._baglantilar.get(kitap_id)
        if not kume:
            return
        kopuk_baglantilar: set[WebSocket] = set()
        for baglanti in list(kume):
            try:
                await baglanti.send_json(mesaj)
            except Exception:  # noqa: BLE001
                kopuk_baglantilar.add(baglanti)
        for baglanti in kopuk_baglantilar:
            self.ayril(kitap_id, baglanti)

    def kullanici_baglan(self, kullanici_id: int, websocket: WebSocket) -> None:
        self._kullanici_baglantilari.setdefault(kullanici_id, set()).add(websocket)

    def kullanici_ayril(self, kullanici_id: int, websocket: WebSocket) -> None:
        kume = self._kullanici_baglantilari.get(kullanici_id)
        if kume is None:
            return
        kume.discard(websocket)
        if not kume:
            del self._kullanici_baglantilari[kullanici_id]

    async def kullaniciya_gonder(self, kullanici_id: int, mesaj: dict) -> None:
        """Belirli bir kullanıcının açık tüm sekmelerine canlı bildirim gönderir."""
        kume = self._kullanici_baglantilari.get(kullanici_id)
        if not kume:
            return
        kopuk_baglantilar: set[WebSocket] = set()
        for baglanti in list(kume):
            try:
                await baglanti.send_json(mesaj)
            except Exception:  # noqa: BLE001
                kopuk_baglantilar.add(baglanti)
        for baglanti in kopuk_baglantilar:
            self.kullanici_ayril(kullanici_id, baglanti)


yonetici = BaglantiYoneticisi()
