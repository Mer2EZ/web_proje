import { useState, type FormEvent } from "react";
import { useLocation, useNavigate } from "react-router";
import { girisYap, kayitOl } from "../api/auth";
import { useAuth } from "../auth/AuthContext";

export function GirisSayfasi() {
  const location = useLocation();
  const navigate = useNavigate();
  const { oturumAc } = useAuth();

  const mod: "giris" | "kayit" =
    location.pathname === "/kayit" ? "kayit" : "giris";
  const [kullaniciAdi, setKullaniciAdi] = useState("");
  const [eposta, setEposta] = useState("");
  const [sifre, setSifre] = useState("");
  const [hata, setHata] = useState<string | null>(null);
  const [bilgi, setBilgi] = useState<string | null>(null);
  const [bekliyor, setBekliyor] = useState(false);

  function sekmeDegistir(hedefYol: "/giris" | "/kayit") {
    setHata(null);
    navigate(hedefYol);
  }

  async function gonder(e: FormEvent) {
    e.preventDefault();
    setHata(null);
    setBilgi(null);
    setBekliyor(true);

    try {
      if (mod === "giris") {
        const sonuc = await girisYap(kullaniciAdi, sifre);
        oturumAc(sonuc.access_token);
        const parcalar = sonuc.access_token.split(".");
        let hedef = "/hesabim";
        if (parcalar.length === 3) {
          try {
            const yuk = JSON.parse(
              atob(parcalar[1].replace(/-/g, "+").replace(/_/g, "/")),
            ) as { rol?: string };
            if (yuk.rol === "kutuphaneci") hedef = "/kutuphaneci";
          } catch {
            // Varsayılan hedef kullanılır
          }
        }
        navigate(hedef);
      } else {
        await kayitOl({ kullaniciAdi, eposta, sifre });
        setBilgi("Kayıt oluşturuldu. Şimdi giriş yapabilirsiniz.");
        setSifre("");
        navigate("/giris");
      }
    } catch (err) {
      setHata(err instanceof Error ? err.message : "İşlem başarısız.");
    } finally {
      setBekliyor(false);
    }
  }

  return (
    <main className="sayfa dar">
      <div className="kart">
        <div className="sekmeler">
          <button
            type="button"
            className={mod === "giris" ? "aktif" : ""}
            onClick={() => sekmeDegistir("/giris")}
          >
            Giriş Yap
          </button>
          <button
            type="button"
            className={mod === "kayit" ? "aktif" : ""}
            onClick={() => sekmeDegistir("/kayit")}
          >
            Kayıt Ol
          </button>
        </div>

        <form className="form" onSubmit={gonder}>
          <label>
            Kullanıcı Adı
            <input
              required
              minLength={3}
              maxLength={50}
              value={kullaniciAdi}
              onChange={(e) => setKullaniciAdi(e.target.value)}
            />
          </label>

          {mod === "kayit" && (
            <label>
              E-posta
              <input
                required
                type="email"
                value={eposta}
                onChange={(e) => setEposta(e.target.value)}
              />
            </label>
          )}

          <label>
            Şifre
            <input
              required
              type="password"
              minLength={mod === "kayit" ? 8 : 1}
              maxLength={72}
              value={sifre}
              onChange={(e) => setSifre(e.target.value)}
            />
          </label>

          {hata && <p className="durum hata">{hata}</p>}
          {bilgi && <p className="durum basari">{bilgi}</p>}

          <button type="submit" className="ana-btn" disabled={bekliyor}>
            {bekliyor
              ? "İşleniyor..."
              : mod === "giris"
                ? "Giriş Yap"
                : "Hesap Oluştur"}
          </button>
        </form>
      </div>
    </main>
  );
}
