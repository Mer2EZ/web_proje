import {
  createContext,
  useContext,
  useState,
  type ReactNode,
} from "react";
import type { OturumKullanicisi, Rol } from "../types";

const TOKEN_ANAHTARI = "kutuphane_token";

function tokenCoz(token: string): OturumKullanicisi | null {
  try {
    const parcalar = token.split(".");
    if (parcalar.length !== 3) return null;
    const base64 = parcalar[1].replace(/-/g, "+").replace(/_/g, "/");
    const json = JSON.parse(atob(base64)) as {
      sub?: string;
      rol?: Rol;
      exp?: number;
    };
    if (json.exp && json.exp * 1000 < Date.now()) {
      return null;
    }
    const id = Number(json.sub);
    if (!Number.isFinite(id) || (json.rol !== "uye" && json.rol !== "kutuphaneci")) {
      return null;
    }
    return { id, rol: json.rol, token };
  } catch {
    return null;
  }
}

interface AuthBaglam {
  kullanici: OturumKullanicisi | null;
  oturumAc: (token: string) => void;
  cikisYap: () => void;
}

const AuthContext = createContext<AuthBaglam | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [kullanici, setKullanici] = useState<OturumKullanicisi | null>(() => {
    const kayitli = localStorage.getItem(TOKEN_ANAHTARI);
    if (!kayitli) return null;
    const cozulen = tokenCoz(kayitli);
    if (!cozulen) {
      localStorage.removeItem(TOKEN_ANAHTARI);
    }
    return cozulen;
  });

  function oturumAc(token: string) {
    const cozulen = tokenCoz(token);
    if (!cozulen) {
      throw new Error("Geçersiz oturum belirteci alındı.");
    }
    localStorage.setItem(TOKEN_ANAHTARI, token);
    setKullanici(cozulen);
  }

  function cikisYap() {
    localStorage.removeItem(TOKEN_ANAHTARI);
    setKullanici(null);
  }

  return (
    <AuthContext.Provider value={{ kullanici, oturumAc, cikisYap }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthBaglam {
  const deger = useContext(AuthContext);
  if (!deger) {
    throw new Error("useAuth yalnızca AuthProvider içinde kullanılabilir.");
  }
  return deger;
}
