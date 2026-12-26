import { useEffect, useState, type FormEvent } from "react";
import { Link, useSearchParams } from "react-router";
import { API_URL } from "../api/istemci";
import { rezervasyonOlustur } from "../api/islemler";
import {
  kategorileriGetir,
  kitaplariGetir,
  type KitapSiralama,
} from "../api/kitaplar";
import { useAuth } from "../auth/AuthContext";
import { useYukle } from "../hooks/useYukle";
import type { Kitap } from "../types";

const BOYUT = 6;

function wsUrlOlustur(kitapId: number): string {
  const url = new URL(API_URL, window.location.origin);
  const protokol = url.protocol === "https:" ? "wss:" : "ws:";
  return `${protokol}//${url.host}/ws/kitaplar/${kitapId}`;
}

export function KatalogSayfasi() {
  const { kullanici } = useAuth();
  const [parametreler, setParametreler] = useSearchParams();
  const [yenileSayac, setYenileSayac] = useState(0);
  const [bildirim, setBildirim] = useState<{
    tip: "basari" | "hata";
    metin: string;
  } | null>(null);

  const kategori = parametreler.get("kategori") ?? "";
  const urlQ = parametreler.get("q") ?? "";
  const hamSirala = parametreler.get("sirala");
  const sirala: KitapSiralama =
    hamSirala === "yazar" || hamSirala === "yayin_yili" ? hamSirala : "baslik";
  const hamSayfa = Number(parametreler.get("sayfa") ?? "1");
  const sayfa = Number.isFinite(hamSayfa) && hamSayfa >= 1 ? hamSayfa : 1;

  const [aramaGirdisi, setAramaGirdisi] = useState(urlQ);
  const [oncekiUrlQ, setOncekiUrlQ] = useState(urlQ);
  if (urlQ !== oncekiUrlQ) {
    setOncekiUrlQ(urlQ);
    setAramaGirdisi(urlQ);
  }

  const durum = useYukle<Kitap[]>(
    (signal) =>
      kitaplariGetir(
        { q: urlQ, kategori, sirala, sayfa, boyut: BOYUT },
        signal,
      ),
    [urlQ, kategori, sirala, sayfa, yenileSayac],
  );

  const kategoriDurum = useYukle<string[]>(
    (signal) => kategorileriGetir(signal),
    [yenileSayac],
  );
  const mevcutKategoriler =
    kategoriDurum.durum === "hazir" ? kategoriDurum.veri : [];
  const kategoriSecenekleri =
    kategori && !mevcutKategoriler.includes(kategori)
      ? [kategori, ...mevcutKategoriler]
      : mevcutKategoriler;

  const gorunenKitapIdleri =
    durum.durum === "hazir" ? durum.veri.map((k) => k.id).join(",") : "";

  useEffect(() => {
    const token = kullanici?.token;
    if (!token || !gorunenKitapIdleri) return;

    const idListesi = gorunenKitapIdleri.split(",").map(Number);
    const soketler: WebSocket[] = [];

    for (const kitapId of idListesi) {
      const ws = new WebSocket(wsUrlOlustur(kitapId));
      ws.onopen = () => {
        ws.send(JSON.stringify({ tip: "kimlik", token }));
      };
      ws.onmessage = (event) => {
        try {
          const veri = JSON.parse(event.data) as { tip?: string };
          if (veri.tip === "nusha_guncellendi") {
            setYenileSayac((s) => s + 1);
          }
        } catch {
          // Geçersiz JSON gelirse yoksay
        }
      };
      soketler.push(ws);
    }

    return () => {
      for (const ws of soketler) {
        ws.close();
      }
    };
  }, [gorunenKitapIdleri, kullanici?.token]);

  function filtreleriGuncelle(degisiklik: {
    q?: string;
    kategori?: string;
    sirala?: KitapSiralama;
    sayfa?: number;
  }) {
    const hedefQ = degisiklik.q !== undefined ? degisiklik.q.trim() : urlQ;
    const hedefKategori =
      degisiklik.kategori !== undefined ? degisiklik.kategori : kategori;
    const hedefSirala =
      degisiklik.sirala !== undefined ? degisiklik.sirala : sirala;
    const hedefSayfa =
      degisiklik.sayfa !== undefined ? degisiklik.sayfa : 1;

    const yeni: Record<string, string> = { sayfa: String(hedefSayfa) };
    if (hedefQ) yeni.q = hedefQ;
    if (hedefKategori) yeni.kategori = hedefKategori;
    if (hedefSirala !== "baslik") yeni.sirala = hedefSirala;
    setParametreler(yeni);
  }

  function aramaGonder(e: FormEvent) {
    e.preventDefault();
    filtreleriGuncelle({ q: aramaGirdisi, sayfa: 1 });
  }

  async function rezerveEt(kitapId: number) {
    if (!kullanici) return;
    setBildirim(null);
    try {
      await rezervasyonOlustur(kullanici.token, kitapId);
      setBildirim({
        tip: "basari",
        metin: `Kitap #${kitapId} için rezervasyon kaydınız alındı.`,
      });
    } catch (err) {
      setBildirim({
        tip: "hata",
        metin:
          err instanceof Error ? err.message : "Rezervasyon oluşturulamadı.",
      });
    }
  }

  const sonrakiPasif =
    durum.durum !== "hazir" || durum.veri.length < BOYUT;

  return (
    <main className="sayfa">
      <header className="ust-bilgi">
        <h1>Kütüphane Kataloğu</h1>
        <div className="filtre-cubugu">
          <form className="arama-formu" onSubmit={aramaGonder}>
            <input
              type="search"
              maxLength={100}
              placeholder="Başlık, yazar veya ISBN ara..."
              aria-label="Katalogda ara"
              value={aramaGirdisi}
              onChange={(e) => setAramaGirdisi(e.target.value)}
            />
            <button type="submit" className="ikincil-btn">
              Ara
            </button>
            {urlQ && (
              <button
                type="button"
                className="ikincil-btn"
                onClick={() => {
                  setAramaGirdisi("");
                  filtreleriGuncelle({ q: "", sayfa: 1 });
                }}
              >
                Temizle
              </button>
            )}
          </form>

          <label className="filtre">
            <span>Kategori:</span>
            <select
              value={kategori}
              onChange={(e) =>
                filtreleriGuncelle({ kategori: e.target.value, sayfa: 1 })
              }
            >
              <option value="">Tümü</option>
              {kategoriSecenekleri.map((kat) => (
                <option key={kat} value={kat}>
                  {kat}
                </option>
              ))}
            </select>
          </label>

          <label className="filtre">
            <span>Sırala:</span>
            <select
              value={sirala}
              onChange={(e) =>
                filtreleriGuncelle({
                  sirala: e.target.value as KitapSiralama,
                  sayfa: 1,
                })
              }
            >
              <option value="baslik">Başlık</option>
              <option value="yazar">Yazar</option>
              <option value="yayin_yili">Yayın Yılı</option>
            </select>
          </label>
        </div>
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
            <article key={kitap.id} className="kart kitap-karti">
              <h2>
                <Link to={`/kitaplar/${kitap.id}`} className="kitap-baslik-link">
                  {kitap.baslik}
                </Link>
              </h2>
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
                  <dt>ISBN</dt>
                  <dd>{kitap.isbn}</dd>
                </div>
                <div>
                  <dt>Raf</dt>
                  <dd>{kitap.rafKodu}</dd>
                </div>
                <div>
                  <dt>Müsait Nüsha</dt>
                  <dd>
                    {kitap.raftaNusha} / {kitap.toplamNusha}
                  </dd>
                </div>
              </dl>

              <div className="kart-eylemler">
                <Link
                  to={`/kitaplar/${kitap.id}`}
                  className="ikincil-btn baglanti-btn"
                >
                  Detay ve Nüshalar
                </Link>
                {kullanici && kitap.raftaNusha === 0 && (
                  <button
                    type="button"
                    className="ana-btn"
                    onClick={() => rezerveEt(kitap.id)}
                  >
                    Rezerve Et
                  </button>
                )}
              </div>
            </article>
          ))}
        </section>
      )}

      <nav className="sayfalama" aria-label="Sayfalama">
        <button
          type="button"
          disabled={sayfa <= 1}
          onClick={() => filtreleriGuncelle({ sayfa: sayfa - 1 })}
        >
          Önceki
        </button>
        <span>Sayfa {sayfa}</span>
        <button
          type="button"
          disabled={sonrakiPasif}
          onClick={() => filtreleriGuncelle({ sayfa: sayfa + 1 })}
        >
          Sonraki
        </button>
      </nav>
    </main>
  );
}
