import { useState } from "react";
import { Link, useParams } from "react-router";
import { nushalariGetir, rezervasyonOlustur } from "../api/islemler";
import { kitapGetir } from "../api/kitaplar";
import { useAuth } from "../auth/AuthContext";
import { useKitapSocket } from "../hooks/useKitapSocket";
import { useYukle } from "../hooks/useYukle";
import type { Kitap, Nusha, NushaDurumu } from "../types";

const NUSHA_SAYFA_BOYUTU = 5;

function durumEtiketi(durum: NushaDurumu): string {
  if (durum === "rafta") return "Rafta";
  if (durum === "oduncte") return "Ödünçte";
  return "Kayıp";
}

export function KitapDetaySayfasi() {
  const { id } = useParams();
  const kitapId = Number(id);
  const gecerliId = Number.isInteger(kitapId) && kitapId > 0 ? kitapId : null;

  const { kullanici } = useAuth();
  const [yenileSayac, setYenileSayac] = useState(0);
  const [bildirim, setBildirim] = useState<{
    tip: "basari" | "hata";
    metin: string;
  } | null>(null);

  const [nushaArama, setNushaArama] = useState("");
  const [nushaDurumFiltre, setNushaDurumFiltre] = useState<
    "tumu" | NushaDurumu
  >("tumu");
  const [nushaSayfa, setNushaSayfa] = useState(1);

  const kitapDurum = useYukle<Kitap>(
    (signal) => {
      if (!gecerliId)
        return Promise.reject(new Error("Geçersiz kitap numarası."));
      return kitapGetir(gecerliId, signal);
    },
    [gecerliId, yenileSayac],
  );

  const nushaDurum = useYukle<Nusha[]>(
    (signal) => {
      if (!gecerliId) return Promise.resolve([]);
      return nushalariGetir(gecerliId, signal);
    },
    [gecerliId, yenileSayac],
  );

  useKitapSocket(gecerliId, kullanici?.token, () => {
    setYenileSayac((s) => s + 1);
  });

  const filtrelenmisNushalar =
    nushaDurum.durum === "hazir"
      ? nushaDurum.veri.filter((n) => {
          if (nushaDurumFiltre !== "tumu" && n.durum !== nushaDurumFiltre) {
            return false;
          }
          const aranan = nushaArama.trim().toLocaleLowerCase("tr");
          if (!aranan) return true;
          return (
            String(n.id).includes(aranan) ||
            n.barkod.toLocaleLowerCase("tr").includes(aranan)
          );
        })
      : [];

  const toplamKayit = filtrelenmisNushalar.length;
  const toplamSayfa = Math.max(1, Math.ceil(toplamKayit / NUSHA_SAYFA_BOYUTU));
  const gecerliSayfa = Math.min(Math.max(1, nushaSayfa), toplamSayfa);
  const baslangic = (gecerliSayfa - 1) * NUSHA_SAYFA_BOYUTU;
  const gorunenNushalar = filtrelenmisNushalar.slice(
    baslangic,
    baslangic + NUSHA_SAYFA_BOYUTU,
  );

  async function rezerveEt() {
    if (!kullanici || !gecerliId) return;
    setBildirim(null);
    try {
      await rezervasyonOlustur(kullanici.token, gecerliId);
      setBildirim({
        tip: "basari",
        metin:
          "Rezervasyon kaydınız oluşturuldu. Kitap iade edildiğinde bildirim alacaksınız.",
      });
    } catch (err) {
      setBildirim({
        tip: "hata",
        metin:
          err instanceof Error ? err.message : "Rezervasyon oluşturulamadı.",
      });
    }
  }

  return (
    <main className="sayfa">
      <div className="geri-satiri">
        <Link to="/" className="ikincil-btn baglanti-btn">
          ← Kataloğa Dön
        </Link>
      </div>

      {bildirim && (
        <p className={`durum ${bildirim.tip}`}>{bildirim.metin}</p>
      )}

      {kitapDurum.durum === "yukleniyor" && (
        <p className="durum">Yükleniyor...</p>
      )}
      {kitapDurum.durum === "hata" && (
        <p className="durum hata">{kitapDurum.mesaj}</p>
      )}

      {kitapDurum.durum === "hazir" && (
        <>
          <section className="kart bolum">
            <div className="ust-bilgi">
              <div>
                <h1>{kitapDurum.veri.baslik}</h1>
                <p className="yazar">{kitapDurum.veri.yazar}</p>
              </div>
              <div>
                {kitapDurum.veri.raftaNusha === 0 ? (
                  kullanici ? (
                    <button
                      type="button"
                      className="ana-btn"
                      onClick={rezerveEt}
                    >
                      Rezerve Et
                    </button>
                  ) : (
                    <Link to="/giris" className="ikincil-btn baglanti-btn">
                      Rezerve etmek için giriş yapın
                    </Link>
                  )
                ) : (
                  <span className="rozet rozet-rafta">
                    Rafta {kitapDurum.veri.raftaNusha} müsait nüsha var
                  </span>
                )}
              </div>
            </div>

            <dl className="bilgi detay-bilgi">
              <div>
                <dt>ISBN</dt>
                <dd>{kitapDurum.veri.isbn}</dd>
              </div>
              <div>
                <dt>Kategori</dt>
                <dd>{kitapDurum.veri.kategori}</dd>
              </div>
              <div>
                <dt>Yayın Yılı</dt>
                <dd>{kitapDurum.veri.yayinYili}</dd>
              </div>
              <div>
                <dt>Raf Kodu</dt>
                <dd>{kitapDurum.veri.rafKodu}</dd>
              </div>
              <div>
                <dt>Toplam Nüsha</dt>
                <dd>{kitapDurum.veri.toplamNusha}</dd>
              </div>
              <div>
                <dt>Raftaki Müsait Nüsha</dt>
                <dd>{kitapDurum.veri.raftaNusha}</dd>
              </div>
            </dl>
          </section>

          <section className="kart tablo-kapsayici bolum">
            <div className="bolum-ust">
              <h2>Nüsha Durumları</h2>
              <div className="bolum-filtreler">
                <input
                  type="search"
                  placeholder="Barkod veya nüsha ID ara..."
                  value={nushaArama}
                  onChange={(e) => {
                    setNushaArama(e.target.value);
                    setNushaSayfa(1);
                  }}
                />
                <select
                  value={nushaDurumFiltre}
                  aria-label="Nüsha durum filtresi"
                  onChange={(e) => {
                    setNushaDurumFiltre(
                      e.target.value as "tumu" | NushaDurumu,
                    );
                    setNushaSayfa(1);
                  }}
                >
                  <option value="tumu">Tüm Durumlar</option>
                  <option value="rafta">Rafta</option>
                  <option value="oduncte">Ödünçte</option>
                  <option value="kayip">Kayıp</option>
                </select>
              </div>
            </div>

            {nushaDurum.durum === "yukleniyor" && <p>Nüshalar yükleniyor...</p>}
            {nushaDurum.durum === "hata" && (
              <p className="durum hata">{nushaDurum.mesaj}</p>
            )}
            {nushaDurum.durum === "hazir" && nushaDurum.veri.length === 0 && (
              <p>Bu kitaba ait kayıtlı nüsha bulunmuyor.</p>
            )}
            {nushaDurum.durum === "hazir" &&
              nushaDurum.veri.length > 0 &&
              toplamKayit === 0 && (
                <p>Arama/filtre kriterine uygun nüsha bulunamadı.</p>
              )}
            {nushaDurum.durum === "hazir" && toplamKayit > 0 && (
              <>
                <table className="tablo">
                  <thead>
                    <tr>
                      <th>Nüsha ID</th>
                      <th>Barkod</th>
                      <th>Durum</th>
                    </tr>
                  </thead>
                  <tbody>
                    {gorunenNushalar.map((nusha) => (
                      <tr key={nusha.id}>
                        <td>#{nusha.id}</td>
                        <td>{nusha.barkod}</td>
                        <td>
                          <span className={`rozet rozet-${nusha.durum}`}>
                            {durumEtiketi(nusha.durum)}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>

                <div className="tablo-sayfalama">
                  <span className="sayfalama-bilgi">
                    Toplam {toplamKayit} kayıt · Sayfa {gecerliSayfa} /{" "}
                    {toplamSayfa}
                  </span>
                  <div className="satir-eylemler">
                    <button
                      type="button"
                      className="ikincil-btn"
                      disabled={gecerliSayfa <= 1}
                      onClick={() => setNushaSayfa(gecerliSayfa - 1)}
                    >
                      Önceki
                    </button>
                    <button
                      type="button"
                      className="ikincil-btn"
                      disabled={gecerliSayfa >= toplamSayfa}
                      onClick={() => setNushaSayfa(gecerliSayfa + 1)}
                    >
                      Sonraki
                    </button>
                  </div>
                </div>
              </>
            )}
          </section>
        </>
      )}
    </main>
  );
}
