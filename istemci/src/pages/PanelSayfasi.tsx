import { useState, type FormEvent } from "react";
import { Navigate } from "react-router";
import {
  barkodIleOduncVer,
  benimOdunclerim,
  benimRezervasyonlarim,
  iadeAl,
  kitapEkle,
  kullanicilariGetir,
  nushaEkle,
  nushalariGetir,
  rezervasyonIptalEt,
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

export function PanelSayfasi() {
  const { kullanici } = useAuth();
  const [yenileSayac, setYenileSayac] = useState(0);
  const [mesaj, setMesaj] = useState<string | null>(null);
  const [hata, setHata] = useState<string | null>(null);

  // Kütüphaneci barkod ile ödünç ver formu
  const [oduncBarkod, setOduncBarkod] = useState("");
  const [barkodUyeId, setBarkodUyeId] = useState("");

  // Kütüphaneci kitap nüsha detay seçimi
  const [detayKitapId, setDetayKitapId] = useState<number | null>(null);

  // Kütüphaneci nüsha ekle formu
  const [nushaKitapId, setNushaKitapId] = useState("");
  const [barkod, setBarkod] = useState("");

  // Kütüphaneci kitap ekle formu
  const [baslik, setBaslik] = useState("");
  const [yazar, setYazar] = useState("");
  const [isbn, setIsbn] = useState("");
  const [yayinYili, setYayinYili] = useState("2026");
  const [kategori, setKategori] = useState("Roman");
  const [rafKodu, setRafKodu] = useState("");

  const k = kullanici;
  const kutuphaneciMi = k?.rol === "kutuphaneci";

  const oduncDurum = useYukle<Odunc[]>(
    (signal) => {
      if (!k) return Promise.resolve([]);
      return kutuphaneciMi
        ? tumOduncleriGetir(k.token, signal)
        : benimOdunclerim(k.token, signal);
    },
    [k?.token, kutuphaneciMi, yenileSayac],
  );

  const rezervasyonDurum = useYukle<Rezervasyon[]>(
    (signal) => {
      if (!k) return Promise.resolve([]);
      return kutuphaneciMi
        ? tumRezervasyonlariGetir(k.token, signal)
        : benimRezervasyonlarim(k.token, signal);
    },
    [k?.token, kutuphaneciMi, yenileSayac],
  );

  const kitapDurum = useYukle<Kitap[]>(
    (signal) => kitaplariGetir({ sayfa: 1, boyut: 100 }, signal),
    [yenileSayac],
  );

  const kullaniciDurum = useYukle<Kullanici[]>(
    (signal) => {
      if (!k || !kutuphaneciMi) return Promise.resolve([]);
      return kullanicilariGetir(k.token, signal);
    },
    [k?.token, kutuphaneciMi, yenileSayac],
  );

  const nushaDurum = useYukle<Nusha[]>(
    (signal) => {
      if (!detayKitapId) return Promise.resolve([]);
      return nushalariGetir(detayKitapId, signal);
    },
    [detayKitapId, yenileSayac],
  );

  useKitapSocket(detayKitapId, k?.token, () => {
    setYenileSayac((s) => s + 1);
  });

  if (!kullanici) {
    return <Navigate to="/giris" replace />;
  }

  const kitapAdlari = new Map<number, string>();
  if (kitapDurum.durum === "hazir") {
    for (const kitap of kitapDurum.veri) {
      kitapAdlari.set(kitap.id, kitap.baslik);
    }
  }

  const kitapRafta = new Map<number, number>();
  if (kitapDurum.durum === "hazir") {
    for (const kitap of kitapDurum.veri) {
      kitapRafta.set(kitap.id, kitap.raftaNusha);
    }
  }

  const kullaniciAdlari = new Map<number, string>();
  if (kullaniciDurum.durum === "hazir") {
    for (const u of kullaniciDurum.veri) {
      kullaniciAdlari.set(u.id, u.kullaniciAdi);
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

  async function rezervasyonIptalIslemi(rezervasyonId: number) {
    if (!kullanici) return;
    setHata(null);
    setMesaj(null);
    try {
      await rezervasyonIptalEt(kullanici.token, rezervasyonId);
      setMesaj(`Rezervasyon #${rezervasyonId} iptal edildi.`);
      setYenileSayac((s) => s + 1);
    } catch (err) {
      setHata(err instanceof Error ? err.message : "Rezervasyon iptal edilemedi.");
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
      setHata(err instanceof Error ? err.message : "Barkod ile ödünç verilemedi.");
    }
  }

  async function nushaEkleGonder(e: FormEvent) {
    e.preventDefault();
    if (!kullanici) return;
    setHata(null);
    setMesaj(null);
    try {
      const sonuc = await nushaEkle(kullanici.token, Number(nushaKitapId), barkod);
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
      <h1>{kutuphaneciMi ? "Yönetici Paneli" : "Üye Paneli"}</h1>
      <p className="alt-bilgi">
        Kullanıcı ID: {kullanici.id} · Rol: {kullanici.rol}
      </p>

      {mesaj && <p className="durum basari">{mesaj}</p>}
      {hata && <p className="durum hata">{hata}</p>}

      {kutuphaneciMi && (
        <section className="panel-izgara">
          <form className="kart form" onSubmit={barkodOduncGonder}>
            <h2>Barkod ile Ödünç Ver</h2>
            <label>
              Barkod
              <input
                required
                placeholder="ör. BRK-1001"
                value={oduncBarkod}
                onChange={(e) => setOduncBarkod(e.target.value)}
              />
            </label>
            <label>
              Üye Numarası (Kullanıcı ID)
              <input
                required
                type="number"
                min={1}
                value={barkodUyeId}
                onChange={(e) => setBarkodUyeId(e.target.value)}
              />
            </label>
            <button type="submit" className="ana-btn">
              Barkod ile Ver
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
                placeholder="ör. BRK-1001"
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
      )}

      {kutuphaneciMi && (
        <section className="kart tablo-kapsayici bolum">
          <h2>Tüm Kitaplar</h2>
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
                  <th>Raf Kodu</th>
                  <th>Müsait / Toplam</th>
                  <th>Nüshalar</th>
                </tr>
              </thead>
              <tbody>
                {kitapDurum.veri.map((kitap) => (
                  <tr key={kitap.id}>
                    <td>{kitap.id}</td>
                    <td>{kitap.baslik}</td>
                    <td>{kitap.yazar}</td>
                    <td>{kitap.isbn}</td>
                    <td>{kitap.yayinYili}</td>
                    <td>{kitap.kategori}</td>
                    <td>{kitap.rafKodu}</td>
                    <td>
                      {kitap.raftaNusha} / {kitap.toplamNusha}
                    </td>
                    <td>
                      <button
                        type="button"
                        onClick={() =>
                          setDetayKitapId(
                            detayKitapId === kitap.id ? null : kitap.id,
                          )
                        }
                      >
                        {detayKitapId === kitap.id ? "Gizle" : "Nüshaları Gör"}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}

          {detayKitapId !== null && (
            <div style={{ marginTop: "16px" }}>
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
                    </tr>
                  </thead>
                  <tbody>
                    {nushaDurum.veri.map((n) => (
                      <tr key={n.id}>
                        <td>{n.id}</td>
                        <td>{n.barkod}</td>
                        <td>{n.durum}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </div>
          )}
        </section>
      )}

      {kutuphaneciMi && (
        <section className="kart tablo-kapsayici bolum">
          <h2>Üyeler / Kullanıcılar</h2>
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
                    <td>{u.id}</td>
                    <td>{u.kullaniciAdi}</td>
                    <td>{u.eposta}</td>
                    <td>{u.rol}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>
      )}

      <section className="kart tablo-kapsayici bolum">
        <h2>{kutuphaneciMi ? "Tüm Ödünçler" : "Ödünçlerim"}</h2>

        {oduncDurum.durum === "yukleniyor" && <p>Yükleniyor...</p>}
        {oduncDurum.durum === "hata" && (
          <p className="durum hata">{oduncDurum.mesaj}</p>
        )}
        {oduncDurum.durum === "hazir" && oduncDurum.veri.length === 0 && (
          <p>Kayıtlı ödünç yok.</p>
        )}
        {oduncDurum.durum === "hazir" && oduncDurum.veri.length > 0 && (
          <table className="tablo">
            <thead>
              <tr>
                <th>ID</th>
                <th>Nüsha</th>
                <th>Kullanıcı</th>
                <th>Durum</th>
                <th>Son İade</th>
                {kutuphaneciMi && <th>İşlem</th>}
              </tr>
            </thead>
            <tbody>
              {oduncDurum.veri.map((odunc) => (
                <tr key={odunc.id}>
                  <td>{odunc.id}</td>
                  <td>#{odunc.nushaId}</td>
                  <td>
                    #{odunc.kullaniciId}{" "}
                    {kullaniciAdlari.get(odunc.kullaniciId)
                      ? `(${kullaniciAdlari.get(odunc.kullaniciId)})`
                      : ""}
                  </td>
                  <td>
                    {gecikmisMi(odunc) ? (
                      <span className="hata">Gecikmiş</span>
                    ) : (
                      odunc.durum
                    )}
                  </td>
                  <td>{odunc.sonIadeTarihi.slice(0, 10)}</td>
                  {kutuphaneciMi && (
                    <td>
                      {odunc.durum === "aktif" ? (
                        <button
                          type="button"
                          onClick={() => iadeIslemi(odunc.id)}
                        >
                          İade Al
                        </button>
                      ) : (
                        "—"
                      )}
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>

      <section className="kart tablo-kapsayici bolum">
        <h2>{kutuphaneciMi ? "Tüm Rezervasyonlar" : "Rezervasyonlarım"}</h2>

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
                  <th>Kullanıcı</th>
                  <th>Durum</th>
                  <th>Tarih</th>
                  <th>İşlem</th>
                </tr>
              </thead>
              <tbody>
                {rezervasyonDurum.veri.map((rez) => (
                  <tr key={rez.id}>
                    <td>{rez.id}</td>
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
                      {rez.durum === "bekliyor" &&
                      (kitapRafta.get(rez.kitapId) ?? 0) > 0 ? (
                          <span className="basari">bekliyor (müsait nüsha var)</span>
                      ) : rez.durum === "tamamlandi" ? (
                          <span className="basari">teslim alındı (tamamlandı)</span>
                      ) : (
                          rez.durum
                      )}
                    </td>
                    <td>{rez.olusturmaZamani.slice(0, 10)}</td>
                    <td>
                      {rez.durum === "bekliyor" &&
                      rez.kullaniciId === kullanici.id ? (
                        <button
                          type="button"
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

