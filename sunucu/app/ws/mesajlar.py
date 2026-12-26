"""WebSocket mesaj protokolü: tiplenmiş, 'tip' alanı ayırt edici
(discriminator) JSON mesajlar.

Hepsi 'app/modeller.py'deki 'TemelSema' taban sınıfından türer;
bu sayede JSON'a serileştirildiklerindei stemcinin 'src/tipler.ts'teki
'KoltukMesaji' union tipiyle BİREBİR örtüşürler.
"""

from typing import Literal

from app.modeller import TemelSema


class KimlikMesaji(TemelSema):
    """İstemcinin bağlantı KURULDUKTAN sonra gönderdiği İLK mesaj: token
    URL'e HİÇ YAZILMAZ, yalnızca bu uygulama-katmanı mesajıyla taşınır."""
    tip: Literal["kimlik"]
    token: str


class KitapGuncellendiMesaji(TemelSema):
    """Bir koltuğun durumu değiştiğinde o etkinliği izleyen TÜM bağlantılara
    yayınlanan mesaj."""
    tip: Literal["kitap_guncellendi"]
    kitap_id: int
    musait_kopya: int


class HataMesaji(TemelSema):
    """Kimlik doğrulaması BAŞARISIZ olduğunda istemciye gönderilebilecek kısa
    açıklama mesajı. Bu ders sunucuda bunu GÖNDERMEZ (geçersiz token'da
    bağlantı doğrudan '401' koduyla kapatılır); model, istemciyle paylaşılan
    protokol sözleşmesinin bir parçası olarak tanımlı ve yedektir."""
    tip: Literal["hata"]
    mesaj: str
