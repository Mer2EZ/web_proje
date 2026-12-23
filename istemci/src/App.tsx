import { Link, Route, Routes } from "react-router";
import { AuthProvider, useAuth } from "./auth/AuthContext";
import { GirisSayfasi } from "./pages/GirisSayfasi";
import { KatalogSayfasi } from "./pages/KatalogSayfasi";
import { PanelSayfasi } from "./pages/PanelSayfasi";
import "./App.css";

function UstMenu() {
  const { kullanici, cikisYap } = useAuth();

  return (
    <header className="navbar">
      <nav className="navbar-ic">
        <div className="nav-baglantilar">
          <Link to="/">Katalog</Link>
          {kullanici && <Link to="/panel">Panel</Link>}
        </div>
        <div className="nav-sag">
          {kullanici ? (
            <>
              <span className="rozet">{kullanici.rol}</span>
              <button type="button" onClick={cikisYap}>
                Çıkış Yap
              </button>
            </>
          ) : (
            <Link to="/giris" className="giris-link">
              Giriş Yap
            </Link>
          )}
        </div>
      </nav>
    </header>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <UstMenu />
      <Routes>
        <Route path="/" element={<KatalogSayfasi />} />
        <Route path="/kitaplar" element={<KatalogSayfasi />} />
        <Route path="/giris" element={<GirisSayfasi />} />
        <Route path="/panel" element={<PanelSayfasi />} />
      </Routes>
    </AuthProvider>
  );
}
