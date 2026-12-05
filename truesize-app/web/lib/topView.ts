"use client";
import { useEffect, useRef, useState } from "react";
import type { Product } from "./api";
import type { Placed } from "./room";

/** A product seen from straight above, rendered once from its own 3D model and trimmed to its outline.
 *  ar: the outline's width over its height (the model's x side over its z side). */
export type TopView = { src: string; ar: number };

/** "failed": no model, or the 3D could not be drawn; the plan keeps the plain box. */
export type TopViews = Record<string, TopView | "failed">;

export const topKey = (p: Pick<Placed, "productId" | "variantId">) => `${p.productId}:${p.variantId ?? "base"}`;

const CACHE = "truesize_topviews_v3";  // bump when the way pictures are drawn changes
// rooms and the cart share the same browser storage, so the pictures never take more than this
const MAX_CHARS = 700_000, MAX_ONE = 120_000;

function cached(glb: string): TopView | null {
  try { return (JSON.parse(localStorage.getItem(CACHE) || "{}") as Record<string, TopView>)[glb] ?? null; } catch { return null; }
}

function keep(glb: string, v: TopView) {
  if (v.src.length > MAX_ONE) return;  // too big to keep (a browser without WebP); it is drawn again next visit
  try {
    const all = JSON.parse(localStorage.getItem(CACHE) || "{}") as Record<string, TopView>;
    delete all[glb];
    all[glb] = v;
    // drop the oldest until the whole cache fits its share
    const keys = Object.keys(all);
    let size = JSON.stringify(all).length;
    for (const k of keys) {
      if (size <= MAX_CHARS || k === glb) break;
      size -= all[k].src.length + k.length + 20;
      delete all[k];
    }
    localStorage.setItem(CACHE, JSON.stringify(all));
  } catch {}  // a full storage only means it is drawn again next time
}

// the model file of a product, or of one of its colours
const glbs = new Map<string, Promise<string | null>>();
function glbFor(productId: number, variantId: number | null): Promise<string | null> {
  const k = `${productId}:${variantId ?? "base"}`;
  if (!glbs.has(k)) {
    glbs.set(k, fetch(`/api/products/${productId}`)
      .then(r => (r.ok ? (r.json() as Promise<Product>) : null))
      .then(p => {
        if (!p) return null;
        const m = variantId == null ? p.model : p.variants.find(v => v.id === variantId)?.model ?? p.model;
        return m?.glb_url ?? null;
      })
      .catch(() => null)
      .then(glb => { if (!glb) glbs.delete(k); return glb; }));  // no model yet, or the server did not answer: ask again next time
  }
  return glbs.get(k)!;
}

// one model at a time, so the page never holds more than one extra 3D view
let chain: Promise<unknown> = Promise.resolve();
function oneAtATime<T>(job: () => Promise<T>): Promise<T> {
  const run = chain.then(job, job);
  chain = run.catch(() => {});
  return run;
}

type Viewer = HTMLElement & { toDataURL(type?: string): string };

async function render(glb: string): Promise<TopView> {
  await import("@google/model-viewer");
  const mv = document.createElement("model-viewer") as Viewer;
  // model-viewer only draws while it is in the viewport, so it sits there, see-through and behind the page
  Object.assign(mv.style, {
    position: "fixed", left: "0", top: "0", width: "320px", height: "320px",
    opacity: "0", pointerEvents: "none", zIndex: "-1", background: "transparent",
  });
  const attrs: Record<string, string> = {
    // a hair off straight down, so the picture is never turned: x runs to the right, the model's front at the bottom
    "aria-hidden": "true", "camera-orbit": "0deg 0.01deg auto", "min-camera-orbit": "auto 0deg auto",
    // a narrow lens looks almost straight down at every part, so the outline is the footprint
    "field-of-view": "10deg", "min-field-of-view": "10deg", "interaction-prompt": "none",
    // a little darker than the 3D viewer, so pale fabrics still show against the wooden floor
    "shadow-intensity": "0", "environment-image": "neutral", exposure: "0.65", src: glb,
  };
  for (const [k, v] of Object.entries(attrs)) mv.setAttribute(k, v);
  document.body.appendChild(mv);
  try {
    await new Promise<void>((ok, fail) => {
      const t = setTimeout(() => fail(new Error("timeout")), 20000);
      mv.addEventListener("load", () => { clearTimeout(t); ok(); }, { once: true });
      mv.addEventListener("error", () => { clearTimeout(t); fail(new Error("load")); }, { once: true });
    });
    await new Promise(r => setTimeout(r, 400));  // a few frames at the top camera
    return await trim(mv.toDataURL("image/png"));
  } finally {
    mv.remove();
  }
}

/** Cut the picture down to the product's outline (the pixels that are not see-through). */
async function trim(src: string): Promise<TopView> {
  const img = new Image();
  img.src = src;
  await img.decode();
  const c = document.createElement("canvas");
  c.width = img.naturalWidth; c.height = img.naturalHeight;
  const g = c.getContext("2d");
  if (!g || !c.width) throw new Error("no canvas");
  g.drawImage(img, 0, 0);
  const { data } = g.getImageData(0, 0, c.width, c.height);
  let x0 = c.width, y0 = c.height, x1 = -1, y1 = -1;
  for (let y = 0; y < c.height; y++) {
    for (let x = 0; x < c.width; x++) {
      if (data[(y * c.width + x) * 4 + 3] > 16) {
        if (x < x0) x0 = x; if (x > x1) x1 = x;
        if (y < y0) y0 = y; if (y > y1) y1 = y;
      }
    }
  }
  if (x1 < 0) throw new Error("empty");
  const w = x1 - x0 + 1, h = y1 - y0 + 1, s = Math.min(1, 220 / Math.max(w, h));
  const out = document.createElement("canvas");
  out.width = Math.max(1, Math.round(w * s)); out.height = Math.max(1, Math.round(h * s));
  out.getContext("2d")!.drawImage(c, x0, y0, w, h, 0, 0, out.width, out.height);
  return { src: out.toDataURL("image/webp", 0.85), ar: w / h };
}

/** The top views of the products placed in a room, keyed by topKey. Missing while one is still being drawn. */
export function useTopViews(placed: Placed[]): TopViews {
  const [views, setViews] = useState<TopViews>({});
  const asked = useRef(new Set<string>());
  const keys = [...new Set(placed.map(topKey))].sort().join(",");
  useEffect(() => {
    if (!keys) return;
    for (const k of keys.split(",")) {
      if (asked.current.has(k)) continue;
      asked.current.add(k);
      const [pid, vid] = k.split(":");
      glbFor(Number(pid), vid === "base" ? null : Number(vid))
        .then(glb => {
          if (!glb) throw new Error("no model");
          return cached(glb) ?? oneAtATime(() => render(glb)).then(v => { keep(glb, v); return v; });
        })
        .then(v => setViews(s => ({ ...s, [k]: v })), () => {
          asked.current.delete(k);  // tried again when the room changes or is opened again
          setViews(s => ({ ...s, [k]: "failed" }));
        });
    }
  }, [keys]);
  return views;
}
