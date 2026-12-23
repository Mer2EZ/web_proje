export type Rol = "uye" | "kutuphaneci";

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
  durum: string;
}

export interface Odunc {
  id: number;
  nushaId: number;
  kullaniciId: number;
  alisTarihi: string;
  sonIadeTarihi: string;
  iadeTarihi: string | null;
  durum: "aktif" | "iade";
}

export interface Rezervasyon {
  id: number;
  kitapId: number;
  kullaniciId: number;
  olusturmaZamani: string;
  durum: "bekliyor" | "iptal" | "tamamlandi";
}
