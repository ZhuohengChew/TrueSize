"use client";
import { useSyncExternalStore } from "react";
import type { Badge } from "./api";

/** Products the buyer saved for later, kept in this browser like the cart. A product in one colour is one item:
 *  each colour has its own photos, model and size, so the grey and the blue of a stool are saved apart. */
export type SavedItem = {
  id: number; title: string; price: number; cover_url: string | null; badge: Badge | null;
  /** the colour the buyer was looking at; null for the product's own colour */
  variantId: number | null;
  /** its name and swatch, for products that come in more than one colour */
  colour: { name: string; hex: string | null } | null;
  /** the measured size [length, width, height] in mm, when the product has a model at real size */
  size_mm: [number, number, number] | null;
};

const KEY = "truesize_saved";
const EVENT = "truesize-saved";
const EMPTY: SavedItem[] = [];
let cache: { raw: string | null; items: SavedItem[] } = { raw: null, items: EMPTY };

function read(): SavedItem[] {
  let raw: string | null = null;
  try { raw = localStorage.getItem(KEY); } catch {}
  if (raw === cache.raw) return cache.items;
  let items = EMPTY;
  try {
    const v = JSON.parse(raw || "[]");
    if (Array.isArray(v)) items = v.filter(i => i && typeof i.id === "number" && typeof i.title === "string")
      .map(i => ({ variantId: null, colour: null, size_mm: null, badge: null, cover_url: null, price: 0, ...i }));
  } catch {}
  cache = { raw, items };
  return items;
}

/** false when the browser would not store it (private mode, full storage) */
function write(items: SavedItem[]): boolean {
  let ok = true;
  try { localStorage.setItem(KEY, JSON.stringify(items)); } catch { ok = false; }
  window.dispatchEvent(new Event(EVENT));
  return ok;
}

function subscribe(fn: () => void) {
  window.addEventListener(EVENT, fn);
  window.addEventListener("storage", fn);
  return () => { window.removeEventListener(EVENT, fn); window.removeEventListener("storage", fn); };
}

/** null until the page is in the browser */
export function useSaved(): SavedItem[] | null {
  return useSyncExternalStore(subscribe, read, () => null);
}

type Which = Pick<SavedItem, "id" | "variantId">;
/** the same product in the same colour */
export const isSame = (a: Which, b: Which) => a.id === b.id && (a.variantId ?? null) === (b.variantId ?? null);
export const savedKey = (i: Which) => `${i.id}:${i.variantId ?? "base"}`;

/** Save it, or unsave it when that colour is already saved. Returns whether it is saved now, or "failed". */
export function toggleSaved(item: SavedItem): boolean | "failed" {
  const items = read();
  if (items.some(i => isSame(i, item))) return write(items.filter(i => !isSame(i, item))) ? false : "failed";
  return write([item, ...items]) ? true : "failed";
}

export function removeSaved(item: Which) {
  write(read().filter(i => !isSame(i, item)));
}
