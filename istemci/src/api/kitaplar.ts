import type { Kitap } from "../types";
import { apiIstek } from "./istemci";

export type KitapSiralama = "baslik" | "yazar" | "yayin_yili";

export interface KitapFiltre {
  q?: string;
  kategori?: string;
  sirala?: KitapSiralama;
  sayfa?: number;
  boyut?: number;
}

export async function kitaplariGetir(
  filtre: KitapFiltre,
  signal?: AbortSignal,
): Promise<Kitap[]> {
  const params = new URLSearchParams();
  if (filtre.q?.trim()) {
    params.set("q", filtre.q.trim());
  }
  if (filtre.kategori) {
    params.set("kategori", filtre.kategori);
  }
  if (filtre.sirala) {
    params.set("sirala", filtre.sirala);
  }
  params.set("sayfa", String(filtre.sayfa ?? 1));
  if (filtre.boyut) {
    params.set("boyut", String(filtre.boyut));
  }

  return apiIstek<Kitap[]>(`/kitaplar?${params.toString()}`, { signal });
}

export function kitapGetir(
  kitapId: number,
  signal?: AbortSignal,
): Promise<Kitap> {
  return apiIstek<Kitap>(`/kitaplar/${kitapId}`, { signal });
}

export function kategorileriGetir(signal?: AbortSignal): Promise<string[]> {
  return apiIstek<string[]>("/kitaplar/kategoriler", { signal });
}
