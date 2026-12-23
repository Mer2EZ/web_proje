import { useState } from "react";
import { useSearchParams } from "react-router";
import { rezervasyonOlustur } from "../api/islemler";
import { kitaplariGetir } from "../api/kitaplar";
import { useAuth } from "../auth/AuthContext";
import { useYukle } from "../hooks/useYukle";
import type { Kitap } from "../types";

const BOYUT = 6;
const KATEGORILER = [
  "",
  "Roman",
  "Bilim",
  "Tarih",
  "Bilgisayar & Yazılım",
];

export function KatalogSayfasi() {
  const { kullanici } = useAuth();
  const [parametreler, setParametreler] = useSearchParams();
  const [bildirim, setBildirim] = useState<{ tip: "basari" | "hata"; metin: string } | null>(null);

  const kategori = parametreler.get("kategori") ?? "";
  const hamSayfa = Number(parametreler.get("sayfa") ?? "1");
  const sayfa = Number.isFinite(hamSayfa) && hamSayfa >= 1 ? hamSayfa : 1;

  const durum = useYukle<Kitap[]>(
    (signal) => kitaplariGetir({ kategori, sayfa, boyut: BOYUT }, signal),
    [kategori, sayfa],
  );

  function kategoriDegistir(yeniKategori: string) {
    const yeni: Record<string, string> = { sayfa: "1" };
    if (yeniKategori) {
      yeni.kategori = yeniKategori;
    }
    setParametreler(yeni);
  }

  function sayfaDegistir(yeniSayfa: number) {
    const yeni: Record<string, string> = { sayfa: String(yeniSayfa) };
    if (kategori) {
      yeni.kategori = kategori;
    }
    setParametreler(yeni);
  }

  async function rezerveEt(kitapId: number) {
    if (!kullanici) return;
    setBildirim(null);
    try {
      await rezervasyonOlustur(kullanici.token, kitapId);
      setBildirim({ tip: "basari", metin: `Kitap #${kitapId} rezerve edildi.` });
    } catch (err) {
      setBildirim({
        tip: "hata",
        metin: err instanceof Error ? err.message : "Rezervasyon oluşturulamadı.",
      });
    }
  }

  const sonrakiPasif =
    durum.durum !== "hazir" || durum.veri.length < BOYUT;

  return (
    <main className="sayfa">
      <header className="ust-bilgi">
        <h1>Kütüphane Kataloğu</h1>
        <label className="filtre">
          <span>Kategori:</span>
          <select
            value={kategori}
            onChange={(e) => kategoriDegistir(e.target.value)}
          >
            {KATEGORILER.map((kat) => (
              <option key={kat || "hepsi"} value={kat}>
                {kat || "Tümü"}
              </option>
            ))}
          </select>
        </label>
      </header>

      {bildirim && (
        <p className={`durum ${bildirim.tip}`}>{bildirim.metin}</p>
      )}

      {durum.durum === "yukleniyor" && <p className="durum">Yükleniyor...</p>}
      {durum.durum === "hata" && <p className="durum hata">{durum.mesaj}</p>}

      {durum.durum === "hazir" && durum.veri.length === 0 && (
        <p className="durum">Bu filtreye uygun kitap bulunamadı.</p>
      )}

      {durum.durum === "hazir" && durum.veri.length > 0 && (
        <section className="izgara">
          {durum.veri.map((kitap) => (
            <article key={kitap.id} className="kart">
              <h2>{kitap.baslik}</h2>
              <p className="yazar">{kitap.yazar}</p>
              <dl className="bilgi">
                <div>
                  <dt>Kategori</dt>
                  <dd>{kitap.kategori}</dd>
                </div>
                <div>
                  <dt>Yayın Yılı</dt>
                  <dd>{kitap.yayinYili}</dd>
                </div>
                <div>
                  <dt>Raf</dt>
                  <dd>{kitap.rafKodu}</dd>
                </div>
                <div>
                  <dt>Müsait</dt>
                  <dd>
                    {kitap.raftaNusha} / {kitap.toplamNusha}
                  </dd>
                </div>
              </dl>
              {kullanici && kitap.raftaNusha === 0 && (
                <button
                  type="button"
                  className="kart-btn"
                  onClick={() => rezerveEt(kitap.id)}
                >
                  Rezerve Et
                </button>
              )}
            </article>
          ))}
        </section>
      )}

      <nav className="sayfalama" aria-label="Sayfalama">
        <button
          type="button"
          disabled={sayfa <= 1}
          onClick={() => sayfaDegistir(sayfa - 1)}
        >
          Önceki
        </button>
        <span>Sayfa {sayfa}</span>
        <button
          type="button"
          disabled={sonrakiPasif}
          onClick={() => sayfaDegistir(sayfa + 1)}
        >
          Sonraki
        </button>
      </nav>
    </main>
  );
}
