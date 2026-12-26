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
import type {
  Kitap,
  Kullanici,
  Nusha,
  NushaDurumu,
  Odunc,
  Rezervasyon,
  RezervasyonDurumu,
  Rol,
} from "../types";

const TABLO_BOYUTU = 5;

function gecikmisMi(odunc: Odunc): boolean {
  return (
    odunc.durum === "aktif" &&
    new Date(odunc.sonIadeTarihi) < new Date()
  );
}

function sayfala<T>(liste: T[], istenenSayfa: number, boyut = TABLO_BOYUTU) {
  const toplamKayit = liste.length;
  const toplamSayfa = Math.max(1, Math.ceil(toplamKayit / boyut));
  const sayfa = Math.min(Math.max(1, istenenSayfa), toplamSayfa);
  const baslangic = (sayfa - 1) * boyut;
  return {
    veriler: liste.slice(baslangic, baslangic + boyut),
    sayfa,
    toplamSayfa,
    toplamKayit,
  };
}

interface TabloSayfalamaProps {
  sayfa: number;
  toplamSayfa: number;
  toplamKayit: number;
  onSayfaDegistir: (yeniSayfa: number) => void;
}

function TabloSayfalama({
  sayfa,
  toplamSayfa,
  toplamKayit,
  onSayfaDegistir,
}: TabloSayfalamaProps) {
  return (
    <div className="tablo-sayfalama">
      <span className="sayfalama-bilgi">
        Toplam {toplamKayit} kayıt · Sayfa {sayfa} / {toplamSayfa}
      </span>
      <div className="satir-eylemler">
        <button
          type="button"
          className="ikincil-btn"
          disabled={sayfa <= 1}
          onClick={() => onSayfaDegistir(sayfa - 1)}
        >
          Önceki
        </button>
        <button
          type="button"
          className="ikincil-btn"
          disabled={sayfa >= toplamSayfa}
          onClick={() => onSayfaDegistir(sayfa + 1)}
        >
          Sonraki
        </button>
      </div>
    </div>
  );
}

export function KutuphaneciPaneli() {
  const { kullanici } = useAuth();
  const [yenileSayac, setYenileSayac] = useState(0);
  const [mesaj, setMesaj] = useState<string | null>(null);
  const [hata, setHata] = useState<string | null>(null);

  // Barkod ile ödünç ver formu (üye ID elle girilir)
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

  // 1) Katalog ve Nüsha Yönetimi arama/filtre/sayfa durumları
  const [kitapArama, setKitapArama] = useState("");
  const [kitapKategoriFiltre, setKitapKategoriFiltre] = useState("");
  const [kitapStokFiltre, setKitapStokFiltre] = useState<
    "tumu" | "musait" | "tukendi"
  >("tumu");
  const [kitapSayfa, setKitapSayfa] = useState(1);

  // 2) Tüm Ödünçler arama/filtre/sayfa durumları
  const [oduncArama, setOduncArama] = useState("");
  const [oduncDurumFiltre, setOduncDurumFiltre] = useState<
    "tumu" | "aktif" | "gecikmis" | "iade"
  >("tumu");
  const [oduncSayfa, setOduncSayfa] = useState(1);

  // 3) Tüm Rezervasyonlar arama/filtre/sayfa durumları
  const [rezArama, setRezArama] = useState("");
  const [rezDurumFiltre, setRezDurumFiltre] = useState<
    "tumu" | RezervasyonDurumu
  >("tumu");
  const [rezSayfa, setRezSayfa] = useState(1);

  // 4) Kayıtlı Kullanıcılar arama/filtre/sayfa durumları
  const [kullaniciArama, setKullaniciArama] = useState("");
  const [kullaniciRolFiltre, setKullaniciRolFiltre] = useState<"tumu" | Rol>(
    "tumu",
  );
  const [kullaniciSayfa, setKullaniciSayfa] = useState(1);

  // 5) Seçili Kitabın Nüshaları arama/filtre/sayfa durumları
  const [nushaArama, setNushaArama] = useState("");
  const [nushaDurumFiltre, setNushaDurumFiltre] = useState<
    "tumu" | NushaDurumu
  >("tumu");
  const [nushaSayfa, setNushaSayfa] = useState(1);

  const kutuphaneciMi = kullanici?.rol === "kutuphaneci";
  const sunucuGecikmisSorgusu = oduncDurumFiltre === "gecikmis";

  const oduncDurum = useYukle<Odunc[]>(
    (signal) => {
      if (!kullanici || !kutuphaneciMi) return Promise.resolve([]);
      return tumOduncleriGetir(kullanici.token, signal, sunucuGecikmisSorgusu);
    },
    [kullanici?.token, kutuphaneciMi, sunucuGecikmisSorgusu, yenileSayac],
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
  const kategoriKumesi = new Set<string>();
  if (kitapDurum.durum === "hazir") {
    for (const k of kitapDurum.veri) {
      kitapAdlari.set(k.id, k.baslik);
      kategoriKumesi.add(k.kategori);
    }
  }
  const mevcutKategoriler = Array.from(kategoriKumesi).sort((a, b) =>
    a.localeCompare(b, "tr"),
  );

  const kullaniciAdlari = new Map<number, string>();
  if (kullaniciDurum.durum === "hazir") {
    for (const u of kullaniciDurum.veri) {
      kullaniciAdlari.set(u.id, u.kullaniciAdi);
    }
  }

  // 1) Kitap filtreleme + 5'erli sayfalama
  const filtrelenmisKitaplar =
    kitapDurum.durum === "hazir"
      ? kitapDurum.veri.filter((k) => {
          if (kitapKategoriFiltre && k.kategori !== kitapKategoriFiltre) {
            return false;
          }
          if (kitapStokFiltre === "musait" && k.raftaNusha === 0) {
            return false;
          }
          if (kitapStokFiltre === "tukendi" && k.raftaNusha > 0) {
            return false;
          }
          const aranan = kitapArama.trim().toLocaleLowerCase("tr");
          if (!aranan) return true;
          return (
            String(k.id).includes(aranan) ||
            k.baslik.toLocaleLowerCase("tr").includes(aranan) ||
            k.yazar.toLocaleLowerCase("tr").includes(aranan) ||
            k.isbn.toLocaleLowerCase("tr").includes(aranan) ||
            k.rafKodu.toLocaleLowerCase("tr").includes(aranan)
          );
        })
      : [];
  const sayfaliKitaplar = sayfala(filtrelenmisKitaplar, kitapSayfa);

  // 2) Ödünç filtreleme + 5'erli sayfalama
  const filtrelenmisOduncler =
    oduncDurum.durum === "hazir"
      ? oduncDurum.veri.filter((o) => {
          if (oduncDurumFiltre === "aktif" && o.durum !== "aktif") {
            return false;
          }
          if (oduncDurumFiltre === "iade" && o.durum !== "iade") {
            return false;
          }
          if (oduncDurumFiltre === "gecikmis" && !gecikmisMi(o)) {
            return false;
          }
          const aranan = oduncArama.trim().toLocaleLowerCase("tr");
          if (!aranan) return true;
          const uyeAdi = (
            kullaniciAdlari.get(o.kullaniciId) ?? ""
          ).toLocaleLowerCase("tr");
          return (
            String(o.id).includes(aranan) ||
            String(o.nushaId).includes(aranan) ||
            String(o.kullaniciId).includes(aranan) ||
            uyeAdi.includes(aranan)
          );
        })
      : [];
  const sayfaliOduncler = sayfala(filtrelenmisOduncler, oduncSayfa);

  // 3) Rezervasyon filtreleme + 5'erli sayfalama
  const filtrelenmisRezervasyonlar =
    rezervasyonDurum.durum === "hazir"
      ? rezervasyonDurum.veri.filter((r) => {
          if (rezDurumFiltre !== "tumu" && r.durum !== rezDurumFiltre) {
            return false;
          }
          const aranan = rezArama.trim().toLocaleLowerCase("tr");
          if (!aranan) return true;
          const kitapAdi = (
            kitapAdlari.get(r.kitapId) ?? ""
          ).toLocaleLowerCase("tr");
          const uyeAdi = (
            kullaniciAdlari.get(r.kullaniciId) ?? ""
          ).toLocaleLowerCase("tr");
          return (
            String(r.id).includes(aranan) ||
            String(r.kitapId).includes(aranan) ||
            String(r.kullaniciId).includes(aranan) ||
            kitapAdi.includes(aranan) ||
            uyeAdi.includes(aranan)
          );
        })
      : [];
  const sayfaliRezervasyonlar = sayfala(filtrelenmisRezervasyonlar, rezSayfa);

  // 4) Kullanıcı filtreleme + 5'erli sayfalama
  const filtrelenmisKullanicilar =
    kullaniciDurum.durum === "hazir"
      ? kullaniciDurum.veri.filter((u) => {
          if (kullaniciRolFiltre !== "tumu" && u.rol !== kullaniciRolFiltre) {
            return false;
          }
          const aranan = kullaniciArama.trim().toLocaleLowerCase("tr");
          if (!aranan) return true;
          return (
            String(u.id).includes(aranan) ||
            u.kullaniciAdi.toLocaleLowerCase("tr").includes(aranan) ||
            u.eposta.toLocaleLowerCase("tr").includes(aranan)
          );
        })
      : [];
  const sayfaliKullanicilar = sayfala(filtrelenmisKullanicilar, kullaniciSayfa);

  // 5) Seçili kitabın nüshalarını barkod/ID ve duruma göre filtreleme + 5'erli sayfalama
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
  const sayfaliNushalar = sayfala(filtrelenmisNushalar, nushaSayfa);

  function kitapNushaPaneliAcKapat(kitapId: number) {
    if (detayKitapId === kitapId) {
      setDetayKitapId(null);
    } else {
      setDetayKitapId(kitapId);
      setNushaArama("");
      setNushaDurumFiltre("tumu");
      setNushaSayfa(1);
      setDuzenlenenNushaId(null);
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
      setMesaj(
        `Nüsha #${nushaId} barkodu "${guncel.barkod}" olarak güncellendi.`,
      );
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
            Üye Numarası (Kullanıcı ID)
            <input
              required
              type="number"
              min={1}
              placeholder="ör. 2"
              value={barkodUyeId}
              onChange={(e) => setBarkodUyeId(e.target.value)}
            />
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

      {/* 1. Katalog ve Nüsha Yönetimi */}
      <section className="kart tablo-kapsayici bolum">
        <div className="bolum-ust">
          <h2>Katalog ve Nüsha Yönetimi</h2>
          <div className="bolum-filtreler">
            <input
              type="search"
              placeholder="Başlık, yazar, ISBN, raf ara..."
              value={kitapArama}
              onChange={(e) => {
                setKitapArama(e.target.value);
                setKitapSayfa(1);
              }}
            />
            <select
              value={kitapKategoriFiltre}
              aria-label="Kitap kategori filtresi"
              onChange={(e) => {
                setKitapKategoriFiltre(e.target.value);
                setKitapSayfa(1);
              }}
            >
              <option value="">Tüm Kategoriler</option>
              {mevcutKategoriler.map((kat) => (
                <option key={kat} value={kat}>
                  {kat}
                </option>
              ))}
            </select>
            <select
              value={kitapStokFiltre}
              aria-label="Kitap stok filtresi"
              onChange={(e) => {
                setKitapStokFiltre(
                  e.target.value as "tumu" | "musait" | "tukendi",
                );
                setKitapSayfa(1);
              }}
            >
              <option value="tumu">Tüm Stok Durumları</option>
              <option value="musait">Rafta Müsait Olanlar</option>
              <option value="tukendi">Rafta Kalmayanlar</option>
            </select>
          </div>
        </div>

        {kitapDurum.durum === "yukleniyor" && <p>Yükleniyor...</p>}
        {kitapDurum.durum === "hata" && (
          <p className="durum hata">{kitapDurum.mesaj}</p>
        )}
        {kitapDurum.durum === "hazir" && sayfaliKitaplar.toplamKayit === 0 && (
          <p>Arama/filtre kriterine uygun kitap bulunamadı.</p>
        )}
        {kitapDurum.durum === "hazir" && sayfaliKitaplar.toplamKayit > 0 && (
          <>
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
                {sayfaliKitaplar.veriler.map((kitap) => (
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
                          onClick={() => kitapNushaPaneliAcKapat(kitap.id)}
                        >
                          {detayKitapId === kitap.id
                            ? "Nüshaları Gizle"
                            : "Nüshalar"}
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

            <TabloSayfalama
              sayfa={sayfaliKitaplar.sayfa}
              toplamSayfa={sayfaliKitaplar.toplamSayfa}
              toplamKayit={sayfaliKitaplar.toplamKayit}
              onSayfaDegistir={setKitapSayfa}
            />
          </>
        )}

        {detayKitapId !== null && (
          <div className="alt-panel">
            <div className="bolum-ust">
              <h3>
                #{detayKitapId} {kitapAdlari.get(detayKitapId) ?? ""} — Nüshalar
              </h3>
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

            {nushaDurum.durum === "yukleniyor" && <p>Yükleniyor...</p>}
            {nushaDurum.durum === "hata" && (
              <p className="durum hata">{nushaDurum.mesaj}</p>
            )}
            {nushaDurum.durum === "hazir" && nushaDurum.veri.length === 0 && (
              <p>Bu kitaba ait kayıtlı nüsha yok.</p>
            )}
            {nushaDurum.durum === "hazir" &&
              nushaDurum.veri.length > 0 &&
              sayfaliNushalar.toplamKayit === 0 && (
                <p>Arama/filtre kriterine uygun nüsha bulunamadı.</p>
              )}
            {nushaDurum.durum === "hazir" &&
              sayfaliNushalar.toplamKayit > 0 && (
                <>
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
                      {sayfaliNushalar.veriler.map((n) => (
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
                                      nushaDurumDegistir(
                                        detayKitapId,
                                        n,
                                        "kayip",
                                      )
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
                                  onClick={() =>
                                    nushaSilIslemi(detayKitapId, n)
                                  }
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

                  <TabloSayfalama
                    sayfa={sayfaliNushalar.sayfa}
                    toplamSayfa={sayfaliNushalar.toplamSayfa}
                    toplamKayit={sayfaliNushalar.toplamKayit}
                    onSayfaDegistir={setNushaSayfa}
                  />
                </>
              )}
          </div>
        )}
      </section>

      {/* 2. Tüm Ödünçler */}
      <section className="kart tablo-kapsayici bolum">
        <div className="bolum-ust">
          <h2>
            {oduncDurumFiltre === "gecikmis"
              ? "Gecikmiş Ödünçler"
              : "Tüm Ödünçler"}
          </h2>
          <div className="bolum-filtreler">
            <input
              type="search"
              placeholder="Ödünç ID, nüsha ID, üye ara..."
              value={oduncArama}
              onChange={(e) => {
                setOduncArama(e.target.value);
                setOduncSayfa(1);
              }}
            />
            <select
              value={oduncDurumFiltre}
              aria-label="Ödünç durum filtresi"
              onChange={(e) => {
                setOduncDurumFiltre(
                  e.target.value as "tumu" | "aktif" | "gecikmis" | "iade",
                );
                setOduncSayfa(1);
              }}
            >
              <option value="tumu">Tüm Durumlar</option>
              <option value="aktif">Aktif Ödünçler</option>
              <option value="gecikmis">Gecikmiş Ödünçler</option>
              <option value="iade">İade Edilenler</option>
            </select>
          </div>
        </div>

        {oduncDurum.durum === "yukleniyor" && <p>Yükleniyor...</p>}
        {oduncDurum.durum === "hata" && (
          <p className="durum hata">{oduncDurum.mesaj}</p>
        )}
        {oduncDurum.durum === "hazir" && sayfaliOduncler.toplamKayit === 0 && (
          <p>Arama/filtre kriterine uygun ödünç kaydı bulunamadı.</p>
        )}
        {oduncDurum.durum === "hazir" && sayfaliOduncler.toplamKayit > 0 && (
          <>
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
                {sayfaliOduncler.veriler.map((odunc) => {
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
                          <span
                            className={`rozet rozet-${odunc.durum === "aktif" ? "oduncte" : "rafta"}`}
                          >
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

            <TabloSayfalama
              sayfa={sayfaliOduncler.sayfa}
              toplamSayfa={sayfaliOduncler.toplamSayfa}
              toplamKayit={sayfaliOduncler.toplamKayit}
              onSayfaDegistir={setOduncSayfa}
            />
          </>
        )}
      </section>

      {/* 3. Tüm Rezervasyonlar */}
      <section className="kart tablo-kapsayici bolum">
        <div className="bolum-ust">
          <h2>Tüm Rezervasyonlar</h2>
          <div className="bolum-filtreler">
            <input
              type="search"
              placeholder="Rez. ID, kitap veya üye ara..."
              value={rezArama}
              onChange={(e) => {
                setRezArama(e.target.value);
                setRezSayfa(1);
              }}
            />
            <select
              value={rezDurumFiltre}
              aria-label="Rezervasyon durum filtresi"
              onChange={(e) => {
                setRezDurumFiltre(
                  e.target.value as "tumu" | RezervasyonDurumu,
                );
                setRezSayfa(1);
              }}
            >
              <option value="tumu">Tüm Durumlar</option>
              <option value="bekliyor">Bekleyenler</option>
              <option value="hazir">Hazır Olanlar</option>
              <option value="tamamlandi">Tamamlananlar</option>
              <option value="iptal">İptal Edilenler</option>
            </select>
          </div>
        </div>

        {rezervasyonDurum.durum === "yukleniyor" && <p>Yükleniyor...</p>}
        {rezervasyonDurum.durum === "hata" && (
          <p className="durum hata">{rezervasyonDurum.mesaj}</p>
        )}
        {rezervasyonDurum.durum === "hazir" &&
          sayfaliRezervasyonlar.toplamKayit === 0 && (
            <p>Arama/filtre kriterine uygun rezervasyon bulunamadı.</p>
          )}
        {rezervasyonDurum.durum === "hazir" &&
          sayfaliRezervasyonlar.toplamKayit > 0 && (
            <>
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
                  {sayfaliRezervasyonlar.veriler.map((rez) => (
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

              <TabloSayfalama
                sayfa={sayfaliRezervasyonlar.sayfa}
                toplamSayfa={sayfaliRezervasyonlar.toplamSayfa}
                toplamKayit={sayfaliRezervasyonlar.toplamKayit}
                onSayfaDegistir={setRezSayfa}
              />
            </>
          )}
      </section>

      {/* 4. Kayıtlı Kullanıcılar */}
      <section className="kart tablo-kapsayici bolum">
        <div className="bolum-ust">
          <h2>Kayıtlı Kullanıcılar</h2>
          <div className="bolum-filtreler">
            <input
              type="search"
              placeholder="ID, kullanıcı adı, e-posta ara..."
              value={kullaniciArama}
              onChange={(e) => {
                setKullaniciArama(e.target.value);
                setKullaniciSayfa(1);
              }}
            />
            <select
              value={kullaniciRolFiltre}
              aria-label="Kullanıcı rol filtresi"
              onChange={(e) => {
                setKullaniciRolFiltre(e.target.value as "tumu" | Rol);
                setKullaniciSayfa(1);
              }}
            >
              <option value="tumu">Tüm Roller</option>
              <option value="uye">Üye</option>
              <option value="kutuphaneci">Kütüphaneci</option>
            </select>
          </div>
        </div>

        {kullaniciDurum.durum === "yukleniyor" && <p>Yükleniyor...</p>}
        {kullaniciDurum.durum === "hata" && (
          <p className="durum hata">{kullaniciDurum.mesaj}</p>
        )}
        {kullaniciDurum.durum === "hazir" &&
          sayfaliKullanicilar.toplamKayit === 0 && (
            <p>Arama/filtre kriterine uygun kullanıcı bulunamadı.</p>
          )}
        {kullaniciDurum.durum === "hazir" &&
          sayfaliKullanicilar.toplamKayit > 0 && (
            <>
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
                  {sayfaliKullanicilar.veriler.map((u) => (
                    <tr key={u.id}>
                      <td>#{u.id}</td>
                      <td>{u.kullaniciAdi}</td>
                      <td>{u.eposta}</td>
                      <td>
                        <span className="rozet">{u.rol}</span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>

              <TabloSayfalama
                sayfa={sayfaliKullanicilar.sayfa}
                toplamSayfa={sayfaliKullanicilar.toplamSayfa}
                toplamKayit={sayfaliKullanicilar.toplamKayit}
                onSayfaDegistir={setKullaniciSayfa}
              />
            </>
          )}
      </section>
    </main>
  );
}
