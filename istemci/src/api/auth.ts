import { apiIstek } from "./istemci";

export interface TokenYaniti {
  access_token: string;
  token_type: string;
}

export async function girisYap(
  kullaniciAdi: string,
  sifre: string,
): Promise<TokenYaniti> {
  const form = new URLSearchParams();
  form.set("username", kullaniciAdi);
  form.set("password", sifre);

  return apiIstek<TokenYaniti>("/auth/token", {
    method: "POST",
    body: form,
  });
}

export async function kayitOl(veri: {
  kullaniciAdi: string;
  eposta: string;
  sifre: string;
}): Promise<void> {
  await apiIstek<unknown>("/auth/kayit", {
    method: "POST",
    body: JSON.stringify(veri),
  });
}
