import { useState } from "react";
import { Link, Navigate } from "react-router";
import {
  benimOdunclerim,
  benimRezervasyonlarim,
  rezervasyonIptalEt,
  sureUzat,
} from "../api/islemler";
import { kitaplariGetir } from "../api/kitaplar";
import { useAuth } from "../auth/AuthContext";
import { useBildirimSocket } from "../hooks/useBildirimSocket";
import { useYukle } from "../hooks/useYukle";
import type { Kitap, Odunc, Rezervasyon } from "../types";

function gecikmisMi(odunc: Odunc): boolean {
  return (
    odunc.durum === "aktif" &&
    new Date(odunc.sonIadeTarihi) < new Date()
  );
}

export function HesabimSayfasi() {
  const { kullanici } = useAuth();
  const [yenileSayac, setYenileSayac] = useState(0);
  const [mesaj, setMesaj] = useState<string | null>(null);
  const [hata, setHata] = useState<string | null>(null);

  const oduncDurum = useYukle<Odunc[]>(
    (signal) => {
      if (!kullanici) return Promise.resolve([]);
      return benimOdunclerim(kullanici.token, signal);
    },
    [kullanici?.token, yenileSayac],
  );

  const rezervasyonDurum = useYukle<Rezervasyon[]>(
    (signal) => {
      if (!kullanici) return Promise.resolve([]);
      return benimRezervasyonlarim(kullanici.token, signal);
    },
    [kullanici?.token, yenileSayac],
  );

  const kitapDurum = useYukle<Kitap[]>(
    (signal) => kitaplariGetir({ sayfa: 1, boyut: 100 }, signal),
    [yenileSayac],
  );

  useBildirimSocket(kullanici?.token, () => {
    setYenileSayac((s) => s + 1);
  });

  if (!kullanici) {
    return <Navigate to="/giris" replace />;
  }

  const kitapAdlari = new Map<number, string>();
  if (kitapDurum.durum === "hazir") {
    for (const k of kitapDurum.veri) {
      kitapAdlari.set(k.id, k.baslik);
    }
  }

  async function uzatmaIslemi(oduncId: number) {
    if (!kullanici) return;
    setHata(null);
    setMesaj(null);
    try {
      const guncel = await sureUzat(kullanici.token, oduncId);
      setMesaj(
        `Ödünç #${oduncId} süresi 7 gün uzatıldı. Yeni son iade tarihi: ${guncel.sonIadeTarihi.slice(0, 10)}`,
      );
      setYenileSayac((s) => s + 1);
    } catch (err) {
      setHata(err instanceof Error ? err.message : "Süre uzatılamadı.");
    }
  }

  async function rezervasyonIptalIslemi(rezervasyonId: number) {
    if (!kullanici) return;
    setHata(null);
    setMesaj(null);
    try {
      await rezervasyonIptalEt(kullanici.token, rezervasyonId);
      setMesaj(`Rezervasyon #${rezervasyonId} iptal edildi.`);
      setYenileSayac((s) => s + 1);
    } catch (err) {
      setHata(
        err instanceof Error ? err.message : "Rezervasyon iptal edilemedi.",
      );
    }
  }

  return (
    <main className="sayfa">
      <h1>Hesabım</h1>
      <p className="alt-bilgi">
        Kullanıcı ID: #{kullanici.id} · Rol: {kullanici.rol}
      </p>

      {mesaj && <p className="durum basari">{mesaj}</p>}
      {hata && <p className="durum hata">{hata}</p>}

      <section className="kart tablo-kapsayici bolum">
        <h2>Ödünçlerim</h2>
        {oduncDurum.durum === "yukleniyor" && <p>Yükleniyor...</p>}
        {oduncDurum.durum === "hata" && (
          <p className="durum hata">{oduncDurum.mesaj}</p>
        )}
        {oduncDurum.durum === "hazir" && oduncDurum.veri.length === 0 && (
          <p>Henüz ödünç aldığınız kitap bulunmuyor.</p>
        )}
        {oduncDurum.durum === "hazir" && oduncDurum.veri.length > 0 && (
          <table className="tablo">
            <thead>
              <tr>
                <th>ID</th>
                <th>Nüsha</th>
                <th>Alış Tarihi</th>
                <th>Son İade Tarihi</th>
                <th>Durum</th>
                <th>Süre Uzatma</th>
              </tr>
            </thead>
            <tbody>
              {oduncDurum.veri.map((odunc) => {
                const gecikti = gecikmisMi(odunc);
                return (
                  <tr
                    key={odunc.id}
                    className={gecikti ? "satir-gecikmis" : undefined}
                  >
                    <td>#{odunc.id}</td>
                    <td>Nüsha #{odunc.nushaId}</td>
                    <td>{odunc.alisTarihi.slice(0, 10)}</td>
                    <td>
                      <strong>{odunc.sonIadeTarihi.slice(0, 10)}</strong>
                    </td>
                    <td>
                      {gecikti ? (
                        <span className="rozet rozet-gecikmis">
                          Gecikmiş (İade Süresi Geçti!)
                        </span>
                      ) : odunc.durum === "aktif" ? (
                        <span className="rozet rozet-oduncte">Aktif</span>
                      ) : (
                        <span className="rozet">
                          İade ({odunc.iadeTarihi?.slice(0, 10) ?? ""})
                        </span>
                      )}
                    </td>
                    <td>
                      {odunc.durum === "aktif" ? (
                        odunc.uzatildi ? (
                          <span className="rozet">1 kez uzatıldı</span>
                        ) : (
                          <button
                            type="button"
                            className="ikincil-btn"
                            onClick={() => uzatmaIslemi(odunc.id)}
                          >
                            +7 Gün Uzat
                          </button>
                        )
                      ) : (
                        "—"
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
      </section>

      <section className="kart tablo-kapsayici bolum">
        <h2>Rezervasyonlarım</h2>
        {rezervasyonDurum.durum === "yukleniyor" && <p>Yükleniyor...</p>}
        {rezervasyonDurum.durum === "hata" && (
          <p className="durum hata">{rezervasyonDurum.mesaj}</p>
        )}
        {rezervasyonDurum.durum === "hazir" &&
          rezervasyonDurum.veri.length === 0 && (
            <p>Kayıtlı rezervasyonunuz bulunmuyor.</p>
          )}
        {rezervasyonDurum.durum === "hazir" &&
          rezervasyonDurum.veri.length > 0 && (
            <table className="tablo">
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Kitap</th>
                  <th>Durum</th>
                  <th>Tarih</th>
                  <th>İşlem</th>
                </tr>
              </thead>
              <tbody>
                {rezervasyonDurum.veri.map((rez) => (
                  <tr key={rez.id}>
                    <td>#{rez.id}</td>
                    <td>
                      <Link to={`/kitaplar/${rez.kitapId}`}>
                        #{rez.kitapId}{" "}
                        {kitapAdlari.get(rez.kitapId)
                          ? `— ${kitapAdlari.get(rez.kitapId)}`
                          : ""}
                      </Link>
                    </td>
                    <td>
                      {rez.durum === "hazir" ? (
                        <span className="rozet rozet-hazir">
                          Hazır (Teslim Alabilirsiniz!)
                        </span>
                      ) : rez.durum === "bekliyor" ? (
                        <span className="rozet rozet-oduncte">Sırada Bekliyor</span>
                      ) : rez.durum === "tamamlandi" ? (
                        <span className="rozet rozet-rafta">Tamamlandı</span>
                      ) : (
                        <span className="rozet">İptal Edildi</span>
                      )}
                    </td>
                    <td>{rez.olusturmaZamani.slice(0, 10)}</td>
                    <td>
                      {rez.durum === "bekliyor" || rez.durum === "hazir" ? (
                        <button
                          type="button"
                          className="tehlike-btn"
                          onClick={() => rezervasyonIptalIslemi(rez.id)}
                        >
                          İptal Et
                        </button>
                      ) : (
                        "—"
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
      </section>
    </main>
  );
}
