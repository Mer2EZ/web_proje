import { useEffect, useRef } from "react";
import { API_URL } from "../api/istemci";
import type { RezervasyonHazirOlayi } from "../types";

function bildirimWsUrlOlustur(): string {
  const url = new URL(API_URL, window.location.origin);
  const protokol = url.protocol === "https:" ? "wss:" : "ws:";
  return `${protokol}//${url.host}/ws/bildirimler`;
}

export function useBildirimSocket(
  token: string | undefined,
  onBildirim: (olay: RezervasyonHazirOlayi) => void,
) {
  const callbackRef = useRef(onBildirim);
  useEffect(() => {
    callbackRef.current = onBildirim;
  }, [onBildirim]);

  useEffect(() => {
    if (!token) return;

    let iptalEdildi = false;
    let ws: WebSocket | null = null;
    let yenidenBaglanTimer: number | null = null;

    function baglan() {
      if (iptalEdildi) return;
      ws = new WebSocket(bildirimWsUrlOlustur());

      ws.onopen = () => {
        ws?.send(JSON.stringify({ tip: "kimlik", token }));
      };

      ws.onmessage = (event) => {
        try {
          const veri = JSON.parse(event.data) as Partial<RezervasyonHazirOlayi>;
          if (
            veri.tip === "rezervasyon_hazir" &&
            typeof veri.rezervasyonId === "number" &&
            typeof veri.kitapId === "number" &&
            typeof veri.kitapBaslik === "string"
          ) {
            callbackRef.current(veri as RezervasyonHazirOlayi);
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
  }, [token]);
}
