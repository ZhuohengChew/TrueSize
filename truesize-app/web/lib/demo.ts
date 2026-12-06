"use client";
import { useSyncExternalStore } from "react";
import { SHOWCASE } from "./showcase-mode";

/** Demo mode for the pitch: when it is on, the listing form gets a one-click "Fill demo listing", and the real
 *  Seller Centre pages answer from the recorded pitcher run (lib/demo-api.ts). Kept in this browser only. */
const KEY = "truesize-demo";
/** The listing the demo replays (the pitcher); hidden from My products while demo mode is on. */
export const DEMO_PRODUCT_ID = 33;
const EVENT = "truesize-demo-change";

function subscribe(cb: () => void) {
  window.addEventListener(EVENT, cb);
  window.addEventListener("storage", cb);
  return () => { window.removeEventListener(EVENT, cb); window.removeEventListener("storage", cb); };
}

export function useDemoMode(): [boolean, (on: boolean) => void] {
  const on = useSyncExternalStore(subscribe, () => localStorage.getItem(KEY) === "1", () => false);
  const set = (v: boolean) => {
    if (v) localStorage.setItem(KEY, "1"); else localStorage.removeItem(KEY);
    window.dispatchEvent(new Event(EVENT));
  };
  return [SHOWCASE || on, set];
}

/** Load the 3D viewer code and the recorded models ahead of time (from the photos step), so the review page
 *  shows the first model at once instead of after the viewer's first load. */
export function warmDemo() {
  import("@google/model-viewer").catch(() => {});
  ["generated", "turned", "fixed"].forEach(n => fetch(`/demo/pitcher/${n}.glb`).catch(() => {}));
}
