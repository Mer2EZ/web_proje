import { useEffect, useRef } from "react";
import { API_URL } from "../api/istemci";
import type { NushaDurumu } from "../types";

export interface NushaGuncellendiOlayi {
  tip: "nusha_guncellendi";
  nushaId: number;
  durum: NushaDurumu;
}

function wsUrlOlustur(kitapId: number): string {
  const url = new URL(API_URL, window.location.origin);
  const protokol = url.protocol === "https:" ? "wss:" : "ws:";
  return `${protokol}//${url.host}/ws/kitaplar/${kitapId}`;
}

export function useKitapSocket(
  kitapId: number | null,
  token: string | undefined,
  onGuncelleme: (olay: NushaGuncellendiOlayi) => void,
) {
  const callbackRef = useRef(onGuncelleme);
  useEffect(() => {
    callbackRef.current = onGuncelleme;
  }, [onGuncelleme]);

  useEffect(() => {
    if (!kitapId || !token) return;

    let iptalEdildi = false;
    let ws: WebSocket | null = null;
    let yenidenBaglanTimer: number | null = null;

    function baglan() {
      if (iptalEdildi) return;
      ws = new WebSocket(wsUrlOlustur(kitapId!));

      ws.onopen = () => {
        ws?.send(JSON.stringify({ tip: "kimlik", token }));
      };

      ws.onmessage = (event) => {
        try {
          const veri = JSON.parse(event.data) as Partial<NushaGuncellendiOlayi>;
          if (
            veri.tip === "nusha_guncellendi" &&
            typeof veri.nushaId === "number" &&
            (veri.durum === "oduncte" ||
              veri.durum === "rafta" ||
              veri.durum === "kayip")
          ) {
            callbackRef.current(veri as NushaGuncellendiOlayi);
          }
        } catch {
          // Geçersiz JSON gelirse yoksay
        }
      };

      ws.onclose = (event) => {
        if (iptalEdildi || event.code === 4401) return;
        yenidenBaglanTimer = window.setTimeout(baglan, 3000);
      };
    }

    baglan();

    return () => {
      iptalEdildi = true;
      if (yenidenBaglanTimer !== null) {
        window.clearTimeout(yenidenBaglanTimer);
      }
      ws?.close();
    };
  }, [kitapId, token]);
}
