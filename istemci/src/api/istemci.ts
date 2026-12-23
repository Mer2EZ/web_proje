export const API_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

export async function apiIstek<T>(
  yol: string,
  secenekler: RequestInit = {},
  token?: string | null,
): Promise<T> {
  const headers = new Headers(secenekler.headers);
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  if (
    secenekler.body &&
    !(secenekler.body instanceof URLSearchParams) &&
    !headers.has("Content-Type")
  ) {
    headers.set("Content-Type", "application/json");
  }

  const yanit = await fetch(`${API_URL}${yol}`, {
    ...secenekler,
    headers,
  });

  if (!yanit.ok) {
    let detay = `İstek başarısız (HTTP ${yanit.status})`;
    try {
      const govde = (await yanit.json()) as { detail?: string };
      if (typeof govde.detail === "string") {
        detay = govde.detail;
      }
    } catch {
      // JSON gövdesi yoksa varsayılan mesaj kalsın
    }
    throw new Error(detay);
  }

  if (yanit.status === 204) {
    return undefined as T;
  }
  return yanit.json() as Promise<T>;
}
