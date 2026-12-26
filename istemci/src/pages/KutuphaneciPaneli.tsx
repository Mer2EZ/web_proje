import { useState, type FormEvent } from "react";
import { Link, Navigate } from "react-router";
import {
  barkodIleOduncVer,
  iadeAl,
  kitapEkle,
  kitapGuncelle,
  kitapSil,
  kullanicilariGetir,
  nushaEkle,
  nushaGuncelle,
  nushalariGetir,
  nushaSil,
  tumOduncleriGetir,
  tumRezervasyonlariGetir,
} from "../api/islemler";
import { kitaplariGetir } from "../api/kitaplar";
import { useAuth } from "../auth/AuthContext";
import { useKitapSocket } from "../hooks/useKitapSocket";
import { useYukle } from "../hooks/useYukle";
import type { Kitap, Kullanici, Nusha, Odunc, Rezervasyon } from "../types";

function gecikmisMi(odunc: Odunc): boolean {
  return (
    odunc.durum === "aktif" &&
    new Date(odunc.sonIadeTarihi) < new Date()
  );
}

export function KutuphaneciPaneli() {
  const { kullanici } = useAuth();
  const [yenileSayac, setYenileSayac] = useState(0);
  const [mesaj, setMesaj] = useState<string | null>(null);
  const [hata, setHata] = useState<string | null>(null);

  // Ödünç filtre sekmesi: tümü vs yalnızca gecikmişler (?gecikmis=true)
  const [sadeceGecikmis, setSadeceGecikmis] = useState(false);

  // Barkod ile ödünç ver formu
  const [oduncBarkod, setOduncBarkod] = useState("");
  const [barkodUyeId, setBarkodUyeId] = useState("");

  // Seçili kitap nüsha yönetimi
  const [detayKitapId, setDetayKitapId] = useState<number | null>(null);
  const [duzenlenenNushaId, setDuzenlenenNushaId] = useState<number | null>(
    null,
  );
  const [yeniNushaBarkod, setYeniNushaBarkod] = useState("");

  // Nüsha ekle formu
  const [nushaKitapId, setNushaKitapId] = useState("");
  const [barkod, setBarkod] = useState("");

  // Kitap ekle formu
  const [baslik, setBaslik] = useState("");
  const [yazar, setYazar] = useState("");
  const [isbn, setIsbn] = useState("");
  const [yayinYili, setYayinYili] = useState("2026");
  const [kategori, setKategori] = useState("Roman");
  const [rafKodu, setRafKodu] = useState("");

  // Kitap düzenle formu
  const [duzenlenenKitapId, setDuzenlenenKitapId] = useState<number | null>(
    null,
  );
  const [duzBaslik, setDuzBaslik] = useState("");
  const [duzYazar, setDuzYazar] = useState("");
  const [duzIsbn, setDuzIsbn] = useState("");
  const [duzYayinYili, setDuzYayinYili] = useState("");
  const [duzKategori, setDuzKategori] = useState("");
  const [duzRafKodu, setDuzRafKodu] = useState("");

  const kutuphaneciMi = kullanici?.rol === "kutuphaneci";

  const oduncDurum = useYukle<Odunc[]>(
    (signal) => {
      if (!kullanici || !kutuphaneciMi) return Promise.resolve([]);
      return tumOduncleriGetir(kullanici.token, signal, sadeceGecikmis);
    },
    [kullanici?.token, kutuphaneciMi, sadeceGecikmis, yenileSayac],
  );

  const rezervasyonDurum = useYukle<Rezervasyon[]>(
    (signal) => {
      if (!kullanici || !kutuphaneciMi) return Promise.resolve([]);
      return tumRezervasyonlariGetir(kullanici.token, signal);
    },
    [kullanici?.token, kutuphaneciMi, yenileSayac],
  );

  const kitapDurum = useYukle<Kitap[]>(
    (signal) => {
      if (!kutuphaneciMi) return Promise.resolve([]);
      return kitaplariGetir({ sayfa: 1, boyut: 100 }, signal);
    },
    [kutuphaneciMi, yenileSayac],
  );

  const kullaniciDurum = useYukle<Kullanici[]>(
    (signal) => {
      if (!kullanici || !kutuphaneciMi) return Promise.resolve([]);
      return kullanicilariGetir(kullanici.token, signal);
    },
    [kullanici?.token, kutuphaneciMi, yenileSayac],
  );

  const nushaDurum = useYukle<Nusha[]>(
    (signal) => {
      if (!detayKitapId || !kutuphaneciMi) return Promise.resolve([]);
      return nushalariGetir(detayKitapId, signal);
    },
    [detayKitapId, kutuphaneciMi, yenileSayac],
  );

  useKitapSocket(detayKitapId, kullanici?.token, () => {
    setYenileSayac((s) => s + 1);
  });

  if (!kullanici) {
    return <Navigate to="/giris" replace />;
  }

  if (!kutuphaneciMi) {
    return (
      <main className="sayfa dar">
        <section className="kart">
          <h1>Erişim Reddedildi (403)</h1>
          <p className="durum hata">
            Bu sayfaya yalnızca kütüphaneci hesabıyla erişilebilir.
          </p>
          <Link to="/hesabim" className="ana-btn baglanti-btn">
            Hesabıma Git
          </Link>
        </section>
      </main>
    );
  }

  const kitapAdlari = new Map<number, string>();
  if (kitapDurum.durum === "hazir") {
    for (const kitap of kitapDurum.veri) {
      kitapAdlari.set(kitap.id, kitap.baslik);
    }
  }

  const kullaniciAdlari = new Map<number, string>();
  if (kullaniciDurum.durum === "hazir") {
    for (const u of kullaniciDurum.veri) {
      kullaniciAdlari.set(u.id, u.kullaniciAdi);
    }
  }

  function kitapDuzenlemeBaslat(kitap: Kitap) {
    setDuzenlenenKitapId(kitap.id);
    setDuzBaslik(kitap.baslik);
    setDuzYazar(kitap.yazar);
    setDuzIsbn(kitap.isbn);
    setDuzYayinYili(String(kitap.yayinYili));
    setDuzKategori(kitap.kategori);
    setDuzRafKodu(kitap.rafKodu);
  }

  async function kitapDuzenleGonder(e: FormEvent) {
    e.preventDefault();
    if (!kullanici || duzenlenenKitapId === null) return;
    setHata(null);
    setMesaj(null);
    try {
      const guncel = await kitapGuncelle(kullanici.token, duzenlenenKitapId, {
        baslik: duzBaslik,
        yazar: duzYazar,
        isbn: duzIsbn,
        yayinYili: Number(duzYayinYili),
        kategori: duzKategori,
        rafKodu: duzRafKodu,
      });
      setMesaj(`"${guncel.baslik}" güncellendi.`);
      setDuzenlenenKitapId(null);
      setYenileSayac((s) => s + 1);
    } catch (err) {
      setHata(err instanceof Error ? err.message : "Kitap güncellenemedi.");
    }
  }

  async function kitapSilIslemi(kitap: Kitap) {
    if (!kullanici) return;
    setHata(null);
    setMesaj(null);
    try {
      await kitapSil(kullanici.token, kitap.id);
      setMesaj(`"${kitap.baslik}" (#${kitap.id}) silindi.`);
      if (detayKitapId === kitap.id) setDetayKitapId(null);
      if (duzenlenenKitapId === kitap.id) setDuzenlenenKitapId(null);
      setYenileSayac((s) => s + 1);
    } catch (err) {
      setHata(err instanceof Error ? err.message : "Kitap silinemedi.");
    }
  }

  async function nushaDurumDegistir(
    kitapId: number,
    nusha: Nusha,
    hedefDurum: "rafta" | "kayip",
  ) {
    if (!kullanici) return;
    setHata(null);
    setMesaj(null);
    try {
      await nushaGuncelle(kullanici.token, kitapId, nusha.id, {
        durum: hedefDurum,
      });
      setMesaj(
        `Nüsha #${nusha.id} (${nusha.barkod}) durumu "${hedefDurum}" olarak güncellendi.`,
      );
      setYenileSayac((s) => s + 1);
    } catch (err) {
      setHata(
        err instanceof Error ? err.message : "Nüsha durumu güncellenemedi.",
      );
    }
  }

  async function nushaBarkodKaydet(kitapId: number, nushaId: number) {
    if (!kullanici || !yeniNushaBarkod.trim()) return;
    setHata(null);
    setMesaj(null);
    try {
      const guncel = await nushaGuncelle(kullanici.token, kitapId, nushaId, {
        barkod: yeniNushaBarkod.trim(),
      });
      setMesaj(`Nüsha #${nushaId} barkodu "${guncel.barkod}" olarak güncellendi.`);
      setDuzenlenenNushaId(null);
      setYeniNushaBarkod("");
      setYenileSayac((s) => s + 1);
    } catch (err) {
      setHata(err instanceof Error ? err.message : "Barkod güncellenemedi.");
    }
  }

  async function nushaSilIslemi(kitapId: number, nusha: Nusha) {
    if (!kullanici) return;
    setHata(null);
    setMesaj(null);
    try {
      await nushaSil(kullanici.token, kitapId, nusha.id);
      setMesaj(`Nüsha #${nusha.id} (${nusha.barkod}) silindi.`);
      setYenileSayac((s) => s + 1);
    } catch (err) {
      setHata(err instanceof Error ? err.message : "Nüsha silinemedi.");
    }
  }

  async function iadeIslemi(oduncId: number) {
    if (!kullanici) return;
    setHata(null);
    setMesaj(null);
    try {
      await iadeAl(kullanici.token, oduncId);
      setMesaj(`Ödünç #${oduncId} iade alındı.`);
      setYenileSayac((s) => s + 1);
    } catch (err) {
      setHata(err instanceof Error ? err.message : "İade alınamadı.");
    }
  }

  async function barkodOduncGonder(e: FormEvent) {
    e.preventDefault();
    if (!kullanici) return;
    setHata(null);
    setMesaj(null);
    try {
      const sonuc = await barkodIleOduncVer(kullanici.token, {
        barkod: oduncBarkod.trim(),
        kullaniciId: Number(barkodUyeId),
      });
      setMesaj(`Barkod ile ödünç #${sonuc.id} oluşturuldu.`);
      setOduncBarkod("");
      setBarkodUyeId("");
      setYenileSayac((s) => s + 1);
    } catch (err) {
      setHata(
        err instanceof Error ? err.message : "Barkod ile ödünç verilemedi.",
      );
    }
  }

  async function nushaEkleGonder(e: FormEvent) {
    e.preventDefault();
    if (!kullanici) return;
    setHata(null);
    setMesaj(null);
    try {
      const sonuc = await nushaEkle(
        kullanici.token,
        Number(nushaKitapId),
        barkod.trim(),
      );
      setMesaj(`Nüsha #${sonuc.id} (${sonuc.barkod}) eklendi.`);
      setBarkod("");
      setDetayKitapId(Number(nushaKitapId));
      setYenileSayac((s) => s + 1);
    } catch (err) {
      setHata(err instanceof Error ? err.message : "Nüsha eklenemedi.");
    }
  }

  async function kitapEkleGonder(e: FormEvent) {
    e.preventDefault();
    if (!kullanici) return;
    setHata(null);
    setMesaj(null);
    try {
      const sonuc = await kitapEkle(kullanici.token, {
        baslik,
        yazar,
        isbn,
        yayinYili: Number(yayinYili),
        kategori,
        rafKodu,
      });
      setMesaj(`"${sonuc.baslik}" eklendi (#${sonuc.id}).`);
      setBaslik("");
      setYazar("");
      setIsbn("");
      setRafKodu("");
      setNushaKitapId(String(sonuc.id));
      setDetayKitapId(sonuc.id);
      setYenileSayac((s) => s + 1);
    } catch (err) {
      setHata(err instanceof Error ? err.message : "Kitap eklenemedi.");
    }
  }

  return (
    <main className="sayfa">
      <h1>Kütüphaneci Paneli</h1>
      <p className="alt-bilgi">
        Kullanıcı ID: #{kullanici.id} · Rol: {kullanici.rol}
      </p>

      {mesaj && <p className="durum basari">{mesaj}</p>}
      {hata && <p className="durum hata">{hata}</p>}

      <section className="panel-izgara">
        <form className="kart form" onSubmit={barkodOduncGonder}>
          <h2>Barkod ile Ödünç Ver</h2>
          <label>
            Barkod
            <input
              required
              placeholder="ör. KTP-1001"
              value={oduncBarkod}
              onChange={(e) => setOduncBarkod(e.target.value)}
            />
          </label>
          <label>
            Üye Seçin / ID
            {kullaniciDurum.durum === "hazir" &&
            kullaniciDurum.veri.length > 0 ? (
              <select
                required
                value={barkodUyeId}
                onChange={(e) => setBarkodUyeId(e.target.value)}
              >
                <option value="">-- Üye seçin --</option>
                {kullaniciDurum.veri.map((u) => (
                  <option key={u.id} value={String(u.id)}>
                    #{u.id} — {u.kullaniciAdi} ({u.rol})
                  </option>
                ))}
              </select>
            ) : (
              <input
                required
                type="number"
                min={1}
                value={barkodUyeId}
                onChange={(e) => setBarkodUyeId(e.target.value)}
              />
            )}
          </label>
          <button type="submit" className="ana-btn">
            Ödünç Ver (14 Gün)
          </button>
        </form>

        <form className="kart form" onSubmit={nushaEkleGonder}>
          <h2>Nüsha Ekle</h2>
          <label>
            Kitap Seç
            <select
              required
              value={nushaKitapId}
              onChange={(e) => setNushaKitapId(e.target.value)}
            >
              <option value="">-- Kitap seçin --</option>
              {kitapDurum.durum === "hazir" &&
                kitapDurum.veri.map((kitap) => (
                  <option key={kitap.id} value={String(kitap.id)}>
                    #{kitap.id} {kitap.baslik}
                  </option>
                ))}
            </select>
          </label>
          <label>
            Barkod
            <input
              required
              placeholder="ör. KTP-1003"
              value={barkod}
              onChange={(e) => setBarkod(e.target.value)}
            />
          </label>
          <button type="submit" className="ana-btn">
            Nüsha Kaydet
          </button>
        </form>

        <form className="kart form" onSubmit={kitapEkleGonder}>
          <h2>Kitap Ekle</h2>
          <label>
            Başlık
            <input
              required
              value={baslik}
              onChange={(e) => setBaslik(e.target.value)}
            />
          </label>
          <label>
            Yazar
            <input
              required
              value={yazar}
              onChange={(e) => setYazar(e.target.value)}
            />
          </label>
          <label>
            ISBN
            <input
              required
              value={isbn}
              onChange={(e) => setIsbn(e.target.value)}
            />
          </label>
          <label>
            Yayın Yılı
            <input
              required
              type="number"
              min={1}
              value={yayinYili}
              onChange={(e) => setYayinYili(e.target.value)}
            />
          </label>
          <label>
            Kategori
            <input
              required
              value={kategori}
              onChange={(e) => setKategori(e.target.value)}
            />
          </label>
          <label>
            Raf Kodu
            <input
              required
              value={rafKodu}
              onChange={(e) => setRafKodu(e.target.value)}
            />
          </label>
          <button type="submit" className="ana-btn">
            Kaydet
          </button>
        </form>
      </section>

      {duzenlenenKitapId !== null && (
        <section className="kart bolum">
          <h2>Kitap Düzenle (#{duzenlenenKitapId})</h2>
          <form className="duzenle-izgara" onSubmit={kitapDuzenleGonder}>
            <label>
              Başlık
              <input
                required
                value={duzBaslik}
                onChange={(e) => setDuzBaslik(e.target.value)}
              />
            </label>
            <label>
              Yazar
              <input
                required
                value={duzYazar}
                onChange={(e) => setDuzYazar(e.target.value)}
              />
            </label>
            <label>
              ISBN
              <input
                required
                value={duzIsbn}
                onChange={(e) => setDuzIsbn(e.target.value)}
              />
            </label>
            <label>
              Yayın Yılı
              <input
                required
                type="number"
                min={1}
                value={duzYayinYili}
                onChange={(e) => setDuzYayinYili(e.target.value)}
              />
            </label>
            <label>
              Kategori
              <input
                required
                value={duzKategori}
                onChange={(e) => setDuzKategori(e.target.value)}
              />
            </label>
            <label>
              Raf Kodu
              <input
                required
                value={duzRafKodu}
                onChange={(e) => setDuzRafKodu(e.target.value)}
              />
            </label>
            <div className="satir-eylemler">
              <button type="submit" className="ana-btn">
                Güncellemeyi Kaydet
              </button>
              <button
                type="button"
                className="ikincil-btn"
                onClick={() => setDuzenlenenKitapId(null)}
              >
                Vazgeç
              </button>
            </div>
          </form>
        </section>
      )}

      <section className="kart tablo-kapsayici bolum">
        <h2>Katalog ve Nüsha Yönetimi</h2>
        {kitapDurum.durum === "yukleniyor" && <p>Yükleniyor...</p>}
        {kitapDurum.durum === "hata" && (
          <p className="durum hata">{kitapDurum.mesaj}</p>
        )}
        {kitapDurum.durum === "hazir" && kitapDurum.veri.length === 0 && (
          <p>Kayıtlı kitap yok.</p>
        )}
        {kitapDurum.durum === "hazir" && kitapDurum.veri.length > 0 && (
          <table className="tablo">
            <thead>
              <tr>
                <th>ID</th>
                <th>Başlık</th>
                <th>Yazar</th>
                <th>ISBN</th>
                <th>Yıl</th>
                <th>Kategori</th>
                <th>Raf</th>
                <th>Müsait / Toplam</th>
                <th>İşlemler</th>
              </tr>
            </thead>
            <tbody>
              {kitapDurum.veri.map((kitap) => (
                <tr key={kitap.id}>
                  <td>#{kitap.id}</td>
                  <td>
                    <Link to={`/kitaplar/${kitap.id}`}>{kitap.baslik}</Link>
                  </td>
                  <td>{kitap.yazar}</td>
                  <td>{kitap.isbn}</td>
                  <td>{kitap.yayinYili}</td>
                  <td>{kitap.kategori}</td>
                  <td>{kitap.rafKodu}</td>
                  <td>
                    {kitap.raftaNusha} / {kitap.toplamNusha}
                  </td>
                  <td>
                    <div className="satir-eylemler">
                      <button
                        type="button"
                        className="ikincil-btn"
                        onClick={() =>
                          setDetayKitapId(
                            detayKitapId === kitap.id ? null : kitap.id,
                          )
                        }
                      >
                        {detayKitapId === kitap.id ? "Nüshaları Gizle" : "Nüshalar"}
                      </button>
                      <button
                        type="button"
                        className="ikincil-btn"
                        onClick={() => kitapDuzenlemeBaslat(kitap)}
                      >
                        Düzenle
                      </button>
                      <button
                        type="button"
                        className="tehlike-btn"
                        onClick={() => kitapSilIslemi(kitap)}
                      >
                        Sil
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}

        {detayKitapId !== null && (
          <div className="alt-panel">
            <h3>
              #{detayKitapId} {kitapAdlari.get(detayKitapId) ?? ""} — Nüshalar
            </h3>
            {nushaDurum.durum === "yukleniyor" && <p>Yükleniyor...</p>}
            {nushaDurum.durum === "hata" && (
              <p className="durum hata">{nushaDurum.mesaj}</p>
            )}
            {nushaDurum.durum === "hazir" && nushaDurum.veri.length === 0 && (
              <p>Bu kitaba ait kayıtlı nüsha yok.</p>
            )}
            {nushaDurum.durum === "hazir" && nushaDurum.veri.length > 0 && (
              <table className="tablo">
                <thead>
                  <tr>
                    <th>Nüsha ID</th>
                    <th>Barkod</th>
                    <th>Durum</th>
                    <th>İşlemler</th>
                  </tr>
                </thead>
                <tbody>
                  {nushaDurum.veri.map((n) => (
                    <tr key={n.id}>
                      <td>#{n.id}</td>
                      <td>
                        {duzenlenenNushaId === n.id ? (
                          <div className="satir-eylemler">
                            <input
                              value={yeniNushaBarkod}
                              onChange={(e) =>
                                setYeniNushaBarkod(e.target.value)
                              }
                            />
                            <button
                              type="button"
                              className="ana-btn"
                              onClick={() =>
                                nushaBarkodKaydet(detayKitapId, n.id)
                              }
                            >
                              Kaydet
                            </button>
                            <button
                              type="button"
                              className="ikincil-btn"
                              onClick={() => setDuzenlenenNushaId(null)}
                            >
                              İptal
                            </button>
                          </div>
                        ) : (
                          n.barkod
                        )}
                      </td>
                      <td>
                        <span className={`rozet rozet-${n.durum}`}>
                          {n.durum}
                        </span>
                      </td>
                      <td>
                        <div className="satir-eylemler">
                          {n.durum === "rafta" && (
                            <>
                              <button
                                type="button"
                                className="ikincil-btn"
                                onClick={() => setOduncBarkod(n.barkod)}
                              >
                                Forma Aktar
                              </button>
                              <button
                                type="button"
                                className="ikincil-btn"
                                onClick={() =>
                                  nushaDurumDegistir(detayKitapId, n, "kayip")
                                }
                              >
                                Kayıp İşaretle
                              </button>
                            </>
                          )}
                          {n.durum === "kayip" && (
                            <button
                              type="button"
                              className="ikincil-btn"
                              onClick={() =>
                                nushaDurumDegistir(detayKitapId, n, "rafta")
                              }
                            >
                              Rafa Geri Al
                            </button>
                          )}
                          <button
                            type="button"
                            className="ikincil-btn"
                            onClick={() => {
                              setDuzenlenenNushaId(n.id);
                              setYeniNushaBarkod(n.barkod);
                            }}
                          >
                            Barkod Düzenle
                          </button>
                          {n.durum !== "oduncte" && (
                            <button
                              type="button"
                              className="tehlike-btn"
                              onClick={() => nushaSilIslemi(detayKitapId, n)}
                            >
                              Sil
                            </button>
                          )}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        )}
      </section>

      <section className="kart tablo-kapsayici bolum">
        <div className="ust-bilgi">
          <h2>{sadeceGecikmis ? "Gecikmiş Ödünçler" : "Tüm Ödünçler"}</h2>
          <div className="satir-eylemler">
            <button
              type="button"
              className={!sadeceGecikmis ? "ana-btn" : "ikincil-btn"}
              onClick={() => setSadeceGecikmis(false)}
            >
              Tüm Ödünçler
            </button>
            <button
              type="button"
              className={sadeceGecikmis ? "ana-btn" : "ikincil-btn"}
              onClick={() => setSadeceGecikmis(true)}
            >
              Gecikmiş Ödünçler
            </button>
          </div>
        </div>

        {oduncDurum.durum === "yukleniyor" && <p>Yükleniyor...</p>}
        {oduncDurum.durum === "hata" && (
          <p className="durum hata">{oduncDurum.mesaj}</p>
        )}
        {oduncDurum.durum === "hazir" && oduncDurum.veri.length === 0 && (
          <p>
            {sadeceGecikmis
              ? "Şu anda gecikmiş ödünç bulunmuyor."
              : "Kayıtlı ödünç yok."}
          </p>
        )}
        {oduncDurum.durum === "hazir" && oduncDurum.veri.length > 0 && (
          <table className="tablo">
            <thead>
              <tr>
                <th>ID</th>
                <th>Nüsha</th>
                <th>Üye</th>
                <th>Durum</th>
                <th>Son İade</th>
                <th>Uzatma</th>
                <th>İşlem</th>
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
                    <td>
                      #{odunc.kullaniciId}{" "}
                      {kullaniciAdlari.get(odunc.kullaniciId)
                        ? `(${kullaniciAdlari.get(odunc.kullaniciId)})`
                        : ""}
                    </td>
                    <td>
                      {gecikti ? (
                        <span className="rozet rozet-gecikmis">Gecikmiş</span>
                      ) : (
                        <span className={`rozet rozet-${odunc.durum === "aktif" ? "oduncte" : "rafta"}`}>
                          {odunc.durum}
                        </span>
                      )}
                    </td>
                    <td>{odunc.sonIadeTarihi.slice(0, 10)}</td>
                    <td>{odunc.uzatildi ? "Uzatıldı (+7g)" : "—"}</td>
                    <td>
                      {odunc.durum === "aktif" ? (
                        <button
                          type="button"
                          className="ana-btn"
                          onClick={() => iadeIslemi(odunc.id)}
                        >
                          İade Al
                        </button>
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
        <h2>Tüm Rezervasyonlar</h2>
        {rezervasyonDurum.durum === "yukleniyor" && <p>Yükleniyor...</p>}
        {rezervasyonDurum.durum === "hata" && (
          <p className="durum hata">{rezervasyonDurum.mesaj}</p>
        )}
        {rezervasyonDurum.durum === "hazir" &&
          rezervasyonDurum.veri.length === 0 && <p>Kayıtlı rezervasyon yok.</p>}
        {rezervasyonDurum.durum === "hazir" &&
          rezervasyonDurum.veri.length > 0 && (
            <table className="tablo">
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Kitap</th>
                  <th>Üye</th>
                  <th>Durum</th>
                  <th>Tarih</th>
                </tr>
              </thead>
              <tbody>
                {rezervasyonDurum.veri.map((rez) => (
                  <tr key={rez.id}>
                    <td>#{rez.id}</td>
                    <td>
                      #{rez.kitapId}{" "}
                      {kitapAdlari.get(rez.kitapId)
                        ? `(${kitapAdlari.get(rez.kitapId)})`
                        : ""}
                    </td>
                    <td>
                      #{rez.kullaniciId}{" "}
                      {kullaniciAdlari.get(rez.kullaniciId)
                        ? `(${kullaniciAdlari.get(rez.kullaniciId)})`
                        : ""}
                    </td>
                    <td>
                      {rez.durum === "hazir" ? (
                        <span className="rozet rozet-hazir">
                          hazir (üyeye bildirildi)
                        </span>
                      ) : (
                        <span className="rozet">{rez.durum}</span>
                      )}
                    </td>
                    <td>{rez.olusturmaZamani.slice(0, 10)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
      </section>

      <section className="kart tablo-kapsayici bolum">
        <h2>Kayıtlı Kullanıcılar</h2>
        {kullaniciDurum.durum === "yukleniyor" && <p>Yükleniyor...</p>}
        {kullaniciDurum.durum === "hata" && (
          <p className="durum hata">{kullaniciDurum.mesaj}</p>
        )}
        {kullaniciDurum.durum === "hazir" && kullaniciDurum.veri.length > 0 && (
          <table className="tablo">
            <thead>
              <tr>
                <th>ID</th>
                <th>Kullanıcı Adı</th>
                <th>E-posta</th>
                <th>Rol</th>
              </tr>
            </thead>
            <tbody>
              {kullaniciDurum.veri.map((u) => (
                <tr key={u.id}>
                  <td>#{u.id}</td>
                  <td>{u.kullaniciAdi}</td>
                  <td>{u.eposta}</td>
                  <td>{u.rol}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
    </main>
  );
}
