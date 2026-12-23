from fastapi import WebSocket


class BaglantiYoneticisi:
    def __init__(self) -> None:
        self._baglantilar: dict[int, set[WebSocket]] = {}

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
        for baglanti in kume:
            try:
                await baglanti.send_json(mesaj)
            except Exception:
                kopuk_baglantilar.add(baglanti)
        for baglanti in kopuk_baglantilar:
            self.ayril(kitap_id, baglanti)


yonetici = BaglantiYoneticisi()
