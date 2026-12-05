"use client";
import { useSyncExternalStore } from "react";
import { useApi, type SiteStatus } from "./api";

/**
 * The TrueSize Scan iPhone app (truesize-app/ios): Apple Object Capture with the LiDAR sensor. Safari gives web pages
 * no LiDAR, so the website hands the listing to the app with this link, and the app sends the finished scan to
 * POST /api/seller/products/{id}/scan, then opens the listing's Review page again.
 */
export const SCHEME = "truesize-scan";

/** site: the address the phone opens the website on; the app reaches the API through it, wherever it is hosted */
export const scanLink = (productId: number, site: string) =>
  `${SCHEME}://scan?product=${productId}&site=${encodeURIComponent(site)}`;

export type Device = "iphone" | "android" | "laptop";

function deviceNow(): Device {
  const ua = navigator.userAgent;
  if (/Android/i.test(ua)) return "android";
  // iPadOS calls itself a Mac; Object Capture runs on LiDAR iPads too
  if (/iPhone|iPad|iPod/i.test(ua) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1)) return "iphone";
  return "laptop";
}
const never = () => () => {};

/** The kind of device, after hydration; null while the page renders on the server. */
export const useDevice = () => useSyncExternalStore(never, deviceNow, () => null);

const isLocal = (host: string) => host === "localhost" || host === "127.0.0.1" || host === "[::1]";

/** This site's address as a phone can open it: this one, or the tunnel's public address when the laptop uses localhost. */
export function usePublicOrigin(): { origin: string | null; loading: boolean } {
  const here = typeof window === "undefined" ? null : window.location;
  const local = here ? isLocal(here.hostname) : false;
  const { data: status, loading } = useApi<SiteStatus>(local ? "/api/status" : null);
  return { origin: !here ? null : local ? status?.public_url ?? null : here.origin, loading };
}
