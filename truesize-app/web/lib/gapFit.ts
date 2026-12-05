"use client";
import { useEffect, useState } from "react";
import { send, type Badge, type FitResult } from "./api";
import { cm } from "./format";
import type { Gap } from "./room";

/** Fit answers for the buyer's saved gap, from the backend's fit check (POST /api/products/{id}/fit, fit_calc).
 *  Every check is written to the seller's timeline, so each answer is asked for once per product, colour, model
 *  size and gap, then kept in this browser. */

const KEY = "truesize_fit_cache";
const MAX = 200;

export type FitAsk = { id: number; variantId: number | null; size: [number, number, number] | null };

/** The key of one answer in what useGapFits returns: a product in one colour ("base" is its own colour). */
export const fitId = (id: number, variantId: number | null) => `${id}:${variantId ?? "base"}`;

const keyOf = (a: FitAsk, g: Gap) =>
  `${a.id}:${a.variantId ?? "base"}:${a.size ? a.size.map(v => Math.round(v)).join("x") : "?"}:${g.w}x${g.d}`;

function load(): Record<string, FitResult> {
  try { return JSON.parse(localStorage.getItem(KEY) || "{}"); } catch { return {}; }
}
function keep(k: string, r: FitResult) {
  try {
    const all = load();
    delete all[k];
    all[k] = r;
    const keys = Object.keys(all);
    for (const old of keys.slice(0, Math.max(0, keys.length - MAX))) delete all[old];
    localStorage.setItem(KEY, JSON.stringify(all));
  } catch {}
}

/** fitId(product, colour) -> answer, "error" when the check failed, missing while it is being asked. Keyed by colour
 *  too, because each colour has its own model and size. */
export function useGapFits(asks: FitAsk[] | null, gap: Gap | null): Record<string, FitResult | "error"> {
  const sig = asks && gap ? JSON.stringify({ asks, gap: { w: gap.w, d: gap.d } }) : null;
  const [state, setState] = useState<{ sig: string | null; fits: Record<string, FitResult | "error"> }>({ sig: null, fits: {} });
  useEffect(() => {
    if (!sig) return;
    let live = true;
    const { asks: list, gap: g } = JSON.parse(sig) as { asks: FitAsk[]; gap: Gap };
    const cache = load();
    Promise.all(list.map(async a => {
      const k = keyOf(a, g);
      const id = fitId(a.id, a.variantId);
      if (cache[k]) return [id, cache[k]] as const;
      try {
        const r = await send<FitResult>("POST", `/api/products/${a.id}/fit`, {
          space_mm: { width: g.w * 10, depth: g.d * 10, height: null }, variant_id: a.variantId,
        });
        keep(k, r);
        return [id, r] as const;
      } catch {
        return [id, "error"] as const;
      }
    })).then(pairs => { if (live) setState({ sig, fits: Object.fromEntries(pairs) }); });
    return () => { live = false; };
  }, [sig]);
  return state.sig === sig ? state.fits : {};
}

export type FitLine = { tone: "fits" | "likely" | "no"; text: string };

/** One short line for a product card. "Fits" only on a checked size; "Likely fits" on the seller's number.
 *  The shortfall is the backend's own spare: 2 × (clearance − spare each side), as fit_calc words it. */
export function fitLine(r: FitResult | "error" | undefined, badge: Badge | null): FitLine | null {
  if (!r || r === "error" || r.fits == null) return null;
  if (r.fits) return badge === "verified" ? { tone: "fits", text: "Fits" } : { tone: "likely", text: "Likely fits" };
  const s = r.spare_mm;
  const shortW = s ? Math.max(0, 2 * (r.clearance_mm - s.each_side)) : 0;
  const shortD = s?.depth != null ? Math.max(0, r.clearance_mm - s.depth) : 0;
  if (shortW > 0.05) return { tone: "no", text: `Needs ${cm(shortW)} more` };
  if (shortD > 0.05) return { tone: "no", text: `${cm(shortD)} too deep` };
  return { tone: "no", text: "Doesn't fit" };
}
