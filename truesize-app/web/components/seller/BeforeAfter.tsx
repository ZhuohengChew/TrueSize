"use client";
import { useEffect, useRef, useState } from "react";
import { useApi } from "@/lib/api";
import ModelStage, { type ViewerElement } from "../ModelStage";

type Side = { job_id: number; label: string; glb_url: string; highlight_url: string | null; mean_iou: number | null };
export type Comparison = {
  before: Side; after: Side; seller_words: string | null; current_job_id: number;
  change: { summary: string; max_mm: number; area_cm2: number; removed_cm2: number; texture_share: number; whole: boolean; small: boolean };
};

/** Before and after as two real 3D models side by side. They turn together, and the area that changed is
 *  painted orange on both, so even a 1 mm change is easy to find. */
export default function BeforeAfter({ productId, jobId, busy, onUse, onClose }: {
  productId: number; jobId: number; busy: boolean;
  onUse: (jobId: number) => void;
  onClose: () => void;
}) {
  const { data, error } = useApi<Comparison>(`/api/seller/products/${productId}/versions/${jobId}/compare`);
  const [paint, setPaint] = useState(true);
  const views = useRef<Record<string, ViewerElement>>({});

  // Escape closes; the page behind does not scroll
  useEffect(() => {
    const key = (e: KeyboardEvent) => { if (e.key === "Escape") onClose(); };
    window.addEventListener("keydown", key);
    const overflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => { window.removeEventListener("keydown", key); document.body.style.overflow = overflow; };
  }, [onClose]);

  // turning one model turns the other the same way
  const ready = (side: "before" | "after") => (mv: ViewerElement) => {
    views.current[side] = mv;
    if ((mv as unknown as { _synced?: boolean })._synced) return;
    (mv as unknown as { _synced?: boolean })._synced = true;
    mv.addEventListener("camera-change", e => {
      if ((e as CustomEvent).detail?.source !== "user-interaction") return;
      const other = views.current[side === "before" ? "after" : "before"];
      if (!other) return;
      const o = mv.getCameraOrbit();
      other.cameraOrbit = `${o.theta}rad ${o.phi}rad ${o.radius}m`;
      other.jumpCameraToGoal();
    });
  };

  const src = (s: Side) => (paint && s.highlight_url) || s.glb_url;
  const pct = (x: number | null) => (x == null ? "not scored" : `${Math.round(x * 100)}%`);
  const canPaint = !!(data?.after.highlight_url || data?.before.highlight_url);

  return (
    <div className="fixed inset-0 z-[60] flex items-stretch justify-center bg-black/55 p-0 sm:p-4" role="dialog" aria-modal="true" aria-label="Before and after">
      <div className="flex w-full max-w-6xl flex-col overflow-hidden bg-white shadow-xl sm:rounded-lg">
        <div className="flex items-start justify-between gap-3 border-b border-line px-4 py-3">
          <div className="min-w-0">
            <h2 className="text-base font-bold">Before and after</h2>
            {data?.seller_words && <p className="truncate text-sm text-muted">You asked: “{data.seller_words}”</p>}
          </div>
          <button onClick={onClose} className="h-9 rounded-lg border border-line px-3 text-sm font-semibold">Close</button>
        </div>

        {!data ? (
          <div className="grid flex-1 place-items-center p-8 text-center">
            {error ? <p className="text-sm text-brand">{error.message}</p> : (
              <div className="flex flex-col items-center gap-3 text-sm text-muted">
                <span className="h-9 w-9 animate-spin rounded-full border-[3px] border-line border-t-brand" />
                Preparing both models at real size. The first time takes about 15 seconds.
              </div>
            )}
          </div>
        ) : (
          <>
            <div className="flex flex-wrap items-center gap-3 border-b border-line bg-page px-4 py-3">
              <p className="min-w-0 flex-1 text-sm font-semibold">{data.change.summary}</p>
              {canPaint && (
                <label className="flex cursor-pointer items-center gap-2 text-sm">
                  <input type="checkbox" checked={paint} onChange={e => setPaint(e.target.checked)} className="h-4 w-4 accent-[#ff6e1e]" />
                  <span className="inline-block h-3 w-3 rounded-sm bg-[#ff6e1e]" aria-hidden />
                  Paint what changed
                </label>
              )}
            </div>
            {!canPaint && data.change.texture_share > 0 && (
              <p className="border-b border-line px-4 py-2 text-xs text-muted">
                This was a colour change, so nothing is painted over it. Compare the surfaces directly; drag either model to turn both.
              </p>
            )}
            {paint && canPaint && (
              <p className="border-b border-line px-4 py-2 text-xs text-muted">
                Orange marks the part that changed, on both models. It is not the product&apos;s colour: untick Paint what
                changed to see the real colours.{data.change.small && " This change is small on a product this size, so look closely."}
              </p>
            )}

            <div className="grid min-h-0 flex-1 grid-cols-1 gap-px bg-line md:grid-cols-2">
              {(["before", "after"] as const).map(side => {
                const s = data[side];
                const current = data.current_job_id === s.job_id;
                return (
                  <div key={side} className="flex min-h-[38vh] flex-col bg-white">
                    <div className="flex items-center justify-between px-4 py-2">
                      <div>
                        <span className={`rounded px-2 py-0.5 text-xs font-bold uppercase tracking-wide ${side === "after" ? "bg-brand text-white" : "bg-ink text-white"}`}>{side}</span>
                        <span className="ml-2 text-sm font-semibold">{s.label}</span>
                      </div>
                      <span className="text-xs text-muted">Outline match {pct(s.mean_iou)}</span>
                    </div>
                    <div className="relative min-h-0 flex-1 bg-page">
                      <ModelStage key={src(s)} src={src(s)} alt={`${side} the change`} measured={false} still onReady={ready(side)} />
                    </div>
                    <div className="px-4 py-3">
                      {current ? (
                        <p className="text-center text-sm font-semibold text-ok">Shown on your listing</p>
                      ) : (
                        <button onClick={() => onUse(s.job_id)} disabled={busy}
                          className={`h-10 w-full rounded-lg text-sm font-bold disabled:opacity-50 ${side === "after" ? "bg-brand text-white" : "border border-line"}`}>
                          {side === "after" ? "Keep this change" : "Undo: go back to this"}
                        </button>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          </>
        )}
      </div>
    </div>
  );
}
