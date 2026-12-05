/**
 * Android: "View in your room" opens the TrueSize AR app (native ARCore, anchored, steady).
 * In-browser AR in Chrome drifts and sways on our test phone, so it is only the fallback.
 */

export const APK_PATH = "/truesize-ar.apk";
const PACKAGE = "com.truesize.ar";

export const isAndroid = () => typeof navigator !== "undefined" && /Android/i.test(navigator.userAgent);

/** A phone or tablet (Android, iPhone, iPad). It never gets the laptop's QR code: it cannot scan its own screen. iPadOS calls itself a Mac. */
export const isMobileDevice = () => typeof navigator !== "undefined" &&
  (/Android|iPhone|iPad|iPod/i.test(navigator.userAgent) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1));

/**
 * Chrome intent link. If the app is installed it opens straight into AR; if not, Chrome goes to
 * the fallback page, which offers the app download or in-browser AR.
 */
export function nativeArLink(glbUrl: string, title: string): string {
  const here = window.location;
  const model = new URL(glbUrl, here.href).href;
  const fallback = new URL(`/ar-app?back=${encodeURIComponent(here.pathname)}`, here.href).href;
  const query = `model=${encodeURIComponent(model)}&title=${encodeURIComponent(title)}`;
  return `intent://ar?${query}#Intent;scheme=truesize;package=${PACKAGE};S.browser_fallback_url=${encodeURIComponent(fallback)};end`;
}
