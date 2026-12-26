import { useState } from "react";
import { Link, Navigate, Route, Routes } from "react-router";
import { AuthProvider, useAuth } from "./auth/AuthContext";
import { useBildirimSocket } from "./hooks/useBildirimSocket";
import { GirisSayfasi } from "./pages/GirisSayfasi";
import { HesabimSayfasi } from "./pages/HesabimSayfasi";
import { KatalogSayfasi } from "./pages/KatalogSayfasi";
import { KitapDetaySayfasi } from "./pages/KitapDetaySayfasi";
import { KutuphaneciPaneli } from "./pages/KutuphaneciPaneli";
import type { RezervasyonHazirOlayi } from "./types";
import "./App.css";

function UstMenuVeBildirim() {
  const { kullanici, cikisYap } = useAuth();
  const [canliBildirimler, setCanliBildirimler] = useState<
    RezervasyonHazirOlayi[]
  >([]);

  useBildirimSocket(kullanici?.token, (olay) => {
    setCanliBildirimler((onceki) => {
      if (onceki.some((b) => b.rezervasyonId === olay.rezervasyonId)) {
        return onceki;
      }
      return [olay, ...onceki];
    });
  });

  function bildirimiKapat(rezervasyonId: number) {
    setCanliBildirimler((onceki) =>
      onceki.filter((b) => b.rezervasyonId !== rezervasyonId),
    );
  }

  return (
    <>
      <header className="navbar">
        <nav className="navbar-ic">
          <div className="nav-baglantilar">
            <Link to="/">Katalog</Link>
            {kullanici && <Link to="/hesabim">Hesabım</Link>}
            {kullanici?.rol === "kutuphaneci" && (
              <Link to="/kutuphaneci">Kütüphaneci Paneli</Link>
            )}
          </div>
          <div className="nav-sag">
            {kullanici ? (
              <>
                <span className="rozet">{kullanici.rol}</span>
                <button
                  type="button"
                  onClick={() => {
                    setCanliBildirimler([]);
                    cikisYap();
                  }}
                >
                  Çıkış Yap
                </button>
              </>
            ) : (
              <>
                <Link to="/giris" className="giris-link">
                  Giriş Yap
                </Link>
                <Link to="/kayit" className="giris-link">
                  Kayıt Ol
                </Link>
              </>
            )}
          </div>
        </nav>
      </header>

      {kullanici && canliBildirimler.length > 0 && (
        <div className="canli-bildirim-kapsayici" role="status" aria-live="polite">
          {canliBildirimler.map((b) => (
            <div key={b.rezervasyonId} className="canli-bildirim">
              <div>
                <strong>Rezervasyonunuz Hazır!</strong> "{b.kitapBaslik}" kitabı
                iade edildi ve sizin için ayrıldı.{" "}
                <Link to="/hesabim">Hesabım sayfasından görüntüleyin</Link>
              </div>
              <button
                type="button"
                className="ikincil-btn"
                onClick={() => bildirimiKapat(b.rezervasyonId)}
              >
                Kapat
              </button>
            </div>
          ))}
        </div>
      )}
    </>
  );
}

function PanelYonlendirici() {
  const { kullanici } = useAuth();
  if (!kullanici) return <Navigate to="/giris" replace />;
  return (
    <Navigate
      to={kullanici.rol === "kutuphaneci" ? "/kutuphaneci" : "/hesabim"}
      replace
    />
  );
}

export default function App() {
  return (
    <AuthProvider>
      <UstMenuVeBildirim />
      <Routes>
        <Route path="/" element={<KatalogSayfasi />} />
        <Route path="/kitaplar" element={<KatalogSayfasi />} />
        <Route path="/kitaplar/:id" element={<KitapDetaySayfasi />} />
        <Route path="/giris" element={<GirisSayfasi />} />
        <Route path="/kayit" element={<GirisSayfasi />} />
        <Route path="/hesabim" element={<HesabimSayfasi />} />
        <Route path="/kutuphaneci" element={<KutuphaneciPaneli />} />
        <Route path="/panel" element={<PanelYonlendirici />} />
      </Routes>
    </AuthProvider>
  );
}
