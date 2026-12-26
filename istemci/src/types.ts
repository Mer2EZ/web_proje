export type Rol = "uye" | "kutuphaneci";
export type NushaDurumu = "rafta" | "oduncte" | "kayip";
export type OduncDurumu = "aktif" | "iade";
export type RezervasyonDurumu = "bekliyor" | "hazir" | "iptal" | "tamamlandi";

export interface OturumKullanicisi {
  id: number;
  rol: Rol;
  token: string;
}

export interface Kullanici {
  id: number;
  kullaniciAdi: string;
  eposta: string;
  rol: Rol;
  olusturmaZamani?: string;
}

export interface Kitap {
  id: number;
  baslik: string;
  yazar: string;
  isbn: string;
  yayinYili: number;
  kategori: string;
  rafKodu: string;
  toplamNusha: number;
  raftaNusha: number;
}

export interface Nusha {
  id: number;
  kitapId: number;
  barkod: string;
  durum: NushaDurumu;
}

export interface Odunc {
  id: number;
  nushaId: number;
  kullaniciId: number;
  alisTarihi: string;
  sonIadeTarihi: string;
  iadeTarihi: string | null;
  durum: OduncDurumu;
  uzatildi: boolean;
}

export interface Rezervasyon {
  id: number;
  kitapId: number;
  kullaniciId: number;
  olusturmaZamani: string;
  durum: RezervasyonDurumu;
}

export interface RezervasyonHazirOlayi {
  tip: "rezervasyon_hazir";
  rezervasyonId: number;
  kitapId: number;
  kitapBaslik: string;
}
