import type { Kitap, Kullanici, Nusha, Odunc, Rezervasyon } from "../types";
import { apiIstek } from "./istemci";

export function benimOdunclerim(token: string, signal?: AbortSignal) {
  return apiIstek<Odunc[]>("/oduncler/benim", { signal }, token);
}

export function tumOduncleriGetir(token: string, signal?: AbortSignal) {
  return apiIstek<Odunc[]>("/oduncler", { signal }, token);
}

export function oduncVer(
  token: string,
  veri: { nushaId: number; kullaniciId: number },
) {
  return apiIstek<Odunc>(
    "/oduncler",
    { method: "POST", body: JSON.stringify(veri) },
    token,
  );
}

export function iadeAl(token: string, oduncId: number) {
  return apiIstek<Odunc>(`/oduncler/${oduncId}/iade`, { method: "POST" }, token);
}

export function benimRezervasyonlarim(token: string, signal?: AbortSignal) {
  return apiIstek<Rezervasyon[]>("/rezervasyonlar/benim", { signal }, token);
}

export function tumRezervasyonlariGetir(token: string, signal?: AbortSignal) {
  return apiIstek<Rezervasyon[]>("/rezervasyonlar", { signal }, token);
}

export function rezervasyonOlustur(token: string, kitapId: number) {
  return apiIstek<Rezervasyon>(
    "/rezervasyonlar",
    { method: "POST", body: JSON.stringify({ kitapId }) },
    token,
  );
}

export function rezervasyonIptalEt(token: string, rezervasyonId: number) {
  return apiIstek<void>(
    `/rezervasyonlar/${rezervasyonId}`,
    { method: "DELETE" },
    token,
  );
}

export function kitapEkle(
  token: string,
  veri: Omit<Kitap, "id" | "toplamNusha" | "raftaNusha">,
) {
  return apiIstek<Kitap>(
    "/kitaplar",
    { method: "POST", body: JSON.stringify(veri) },
    token,
  );
}

export function nushalariGetir(kitapId: number, signal?: AbortSignal) {
  return apiIstek<Nusha[]>(`/kitaplar/${kitapId}/nushalar`, { signal });
}

export function nushaEkle(token: string, kitapId: number, barkod: string) {
  return apiIstek<Nusha>(
    `/kitaplar/${kitapId}/nushalar`,
    { method: "POST", body: JSON.stringify({ barkod }) },
    token,
  );
}

export function kullanicilariGetir(token: string, signal?: AbortSignal) {
  return apiIstek<Kullanici[]>("/auth/kullanicilar", { signal }, token);
}

export function barkodIleOduncVer(
  token: string,
  veri: { barkod: string; kullaniciId: number },
) {
  return apiIstek<Odunc>(
    "/oduncler/barkod",
    { method: "POST", body: JSON.stringify(veri) },
    token,
  );
}
