import type { Kitap } from "../types";

const API_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

export interface KitapFiltre {
  kategori?: string;
  sayfa?: number;
  boyut?: number;
}

export async function kitaplariGetir(
  filtre: KitapFiltre,
  signal?: AbortSignal,
): Promise<Kitap[]> {
  const params = new URLSearchParams();
  if (filtre.kategori) {
    params.set("kategori", filtre.kategori);
  }
  params.set("sayfa", String(filtre.sayfa ?? 1));
  if (filtre.boyut) {
    params.set("boyut", String(filtre.boyut));
  }

  const yanit = await fetch(`${API_URL}/kitaplar?${params.toString()}`, {
    signal,
  });

  if (!yanit.ok) {
    throw new Error(`Kitaplar yüklenemedi (HTTP ${yanit.status})`);
  }
  return yanit.json() as Promise<Kitap[]>;
}
