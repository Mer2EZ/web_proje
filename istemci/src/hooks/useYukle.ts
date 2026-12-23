import { useEffect, useState, type DependencyList } from "react";

export type YuklemeDurumu<T> =
  | { durum: "yukleniyor" }
  | { durum: "hata"; mesaj: string }
  | { durum: "hazir"; veri: T };

export function useYukle<T>(
  getir: (signal: AbortSignal) => Promise<T>,
  bagimliliklar: DependencyList,
): YuklemeDurumu<T> {
  const [sonuc, setSonuc] = useState<YuklemeDurumu<T>>({ durum: "yukleniyor" });

  useEffect(() => {
    const controller = new AbortController();
    setSonuc({ durum: "yukleniyor" });

    getir(controller.signal)
      .then((veri) => {
        if (!controller.signal.aborted) {
          setSonuc({ durum: "hazir", veri });
        }
      })
      .catch((hata: unknown) => {
        if (controller.signal.aborted) {
          return;
        }
        const mesaj =
          hata instanceof Error ? hata.message : "Beklenmeyen bir hata oluştu";
        setSonuc({ durum: "hata", mesaj });
      });

    return () => controller.abort();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, bagimliliklar);

  return sonuc;
}
