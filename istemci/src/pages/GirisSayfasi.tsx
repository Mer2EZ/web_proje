import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router";
import { girisYap, kayitOl } from "../api/auth";
import { useAuth } from "../auth/AuthContext";

export function GirisSayfasi() {
  const [mod, setMod] = useState<"giris" | "kayit">("giris");
  const [kullaniciAdi, setKullaniciAdi] = useState("");
  const [eposta, setEposta] = useState("");
  const [sifre, setSifre] = useState("");
  const [hata, setHata] = useState<string | null>(null);
  const [bilgi, setBilgi] = useState<string | null>(null);
  const [bekliyor, setBekliyor] = useState(false);

  const { oturumAc } = useAuth();
  const navigate = useNavigate();

  async function gonder(e: FormEvent) {
    e.preventDefault();
    setHata(null);
    setBilgi(null);
    setBekliyor(true);

    try {
      if (mod === "giris") {
        const sonuc = await girisYap(kullaniciAdi, sifre);
        oturumAc(sonuc.access_token);
        navigate("/panel");
      } else {
        await kayitOl({ kullaniciAdi, eposta, sifre });
        setBilgi("Kayıt oluşturuldu. Şimdi giriş yapabilirsiniz.");
        setMod("giris");
        setSifre("");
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
            onClick={() => {
              setMod("giris");
              setHata(null);
            }}
          >
            Giriş Yap
          </button>
          <button
            type="button"
            className={mod === "kayit" ? "aktif" : ""}
            onClick={() => {
              setMod("kayit");
              setHata(null);
            }}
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
