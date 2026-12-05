"use client";
import { useSyncExternalStore } from "react";

export type CartItem = { id: number; title: string; price: number; cover_url: string | null; qty: number };

const KEY = "truesize_cart";
const EVENT = "truesize-cart";
const EMPTY: CartItem[] = [];
let cache: { raw: string | null; items: CartItem[] } = { raw: null, items: EMPTY };

function read(): CartItem[] {
  let raw: string | null = null;
  try { raw = localStorage.getItem(KEY); } catch {}
  if (raw === cache.raw) return cache.items;
  let items = EMPTY;
  try { const v = JSON.parse(raw || "[]"); if (Array.isArray(v)) items = v; } catch {}
  cache = { raw, items };
  return items;
}

function write(items: CartItem[]) {
  try { localStorage.setItem(KEY, JSON.stringify(items)); } catch {}
  window.dispatchEvent(new Event(EVENT));
}

function subscribe(fn: () => void) {
  window.addEventListener(EVENT, fn);
  window.addEventListener("storage", fn);
  return () => { window.removeEventListener(EVENT, fn); window.removeEventListener("storage", fn); };
}

export function useCart() {
  const items = useSyncExternalStore(subscribe, read, () => EMPTY);
  return {
    items,
    count: items.reduce((n, i) => n + i.qty, 0),
    total: items.reduce((n, i) => n + i.qty * i.price, 0),
  };
}

export function addToCart(item: Omit<CartItem, "qty">, qty = 1) {
  const items = read().map(i => ({ ...i }));
  const hit = items.find(i => i.id === item.id);
  if (hit) hit.qty = Math.min(99, hit.qty + qty); else items.push({ ...item, qty });
  write(items);
}

export function setQty(id: number, qty: number) {
  write(read().map(i => (i.id === id ? { ...i, qty: Math.max(1, Math.min(99, qty)) } : i)));
}

export function removeFromCart(id: number) {
  write(read().filter(i => i.id !== id));
}
