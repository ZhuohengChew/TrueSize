"use client";
import { useEffect, useState } from "react";
import type { SellerPhoto } from "@/lib/api";

const VIEW_NAME: Record<string, string> = { front: "Front", left: "Left", back: "Back", right: "Right", top: "Top", bottom: "Bottom" };

/** The seller's photos, each beside the model seen from the same side. Click one to see both large; the arrow
 *  keys go to the next side. Used on the review page and under the refine chat. */
export default function SidePhotos({ photos, renders, iou, compact = false }: {
  photos: SellerPhoto[]; renders: Record<string, string>; iou: Record<string, number>; compact?: boolean;
}) {
  const list = photos.filter(x => x.url);
  const [open, setOpen] = useState<number | null>(null);

  useEffect(() => {
    if (open == null) return;
    const key = (e: KeyboardEvent) => {
      if (e.key === "Escape") setOpen(null);
      if (e.key === "ArrowRight") setOpen(i => (i == null ? i : (i + 1) % list.length));
      if (e.key === "ArrowLeft") setOpen(i => (i == null ? i : (i - 1 + list.length) % list.length));
    };
    window.addEventListener("keydown", key);
    const overflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => { window.removeEventListener("keydown", key); document.body.style.overflow = overflow; };
  }, [open, list.length]);

  if (!list.length) return null;
  const name = (v: string) => VIEW_NAME[v] ?? v;
  const pct = (v: string) => (iou[v] != null ? `match ${Math.round(iou[v] * 100)}%` : "");
  const cur = open != null ? list[open] : null;

  return (
    <>
      <div className={compact ? "grid grid-cols-2 gap-3 xl:grid-cols-4" : "no-scrollbar mt-3 flex gap-3 overflow-x-auto"}>
        {list.map((x, i) => (
          <figure key={x.view} className={compact ? "" : "w-40 shrink-0"}>
            <button onClick={() => setOpen(i)} aria-label={`View the ${name(x.view)} photo and model large`}
              className="grid w-full grid-cols-2 gap-1 rounded-lg hover:opacity-90 focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img src={x.thumb_url ?? x.url!} alt={`Your ${name(x.view)} photo`} className="aspect-square w-full rounded-lg border border-line object-cover" />
              {renders[x.view]
                // eslint-disable-next-line @next/next/no-img-element
                ? <img src={renders[x.view]} alt={`Model from the ${name(x.view)}`} className="aspect-square w-full rounded-lg border border-line object-cover" />
                : <div className="grid aspect-square place-items-center rounded-lg border border-dashed border-line px-1 text-center text-xs text-muted">No render</div>}
            </button>
            <figcaption className="mt-1 flex justify-between text-xs">
              <span className="font-semibold">{name(x.view)}</span>
              <span className="text-muted">{pct(x.view)}</span>
            </figcaption>
          </figure>
        ))}
      </div>

      {cur && (
        <div className="fixed inset-0 z-[60] flex items-center justify-center bg-black/70 p-2 sm:p-6" role="dialog" aria-modal="true"
          aria-label={`${name(cur.view)} photo and model`} onClick={() => setOpen(null)}>
          <div className="flex max-h-full w-full max-w-5xl flex-col overflow-hidden rounded-lg bg-white" onClick={e => e.stopPropagation()}>
            <div className="flex items-center justify-between gap-3 border-b border-line px-4 py-3">
              <div>
                <h2 className="text-base font-bold">{name(cur.view)}</h2>
                <p className="text-xs text-muted">Your photo beside the model seen from the same side{pct(cur.view) ? ` · outline ${pct(cur.view)}` : ""}</p>
              </div>
              <button onClick={() => setOpen(null)} className="h-9 rounded-lg border border-line px-3 text-sm font-semibold">Close</button>
            </div>
            <div className="grid min-h-0 flex-1 grid-cols-1 gap-px overflow-y-auto bg-line sm:grid-cols-2">
              <figure className="flex flex-col bg-white p-3">
                <figcaption className="mb-2 text-xs font-semibold text-muted">Your photo</figcaption>
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img src={cur.url!} alt={`Your ${name(cur.view)} photo`} className="max-h-[65vh] w-full rounded-lg bg-page object-contain" />
              </figure>
              <figure className="flex flex-col bg-white p-3">
                <figcaption className="mb-2 text-xs font-semibold text-muted">The model</figcaption>
                {renders[cur.view]
                  // eslint-disable-next-line @next/next/no-img-element
                  ? <img src={renders[cur.view]} alt={`Model from the ${name(cur.view)}`} className="max-h-[65vh] w-full rounded-lg bg-page object-contain" />
                  : <div className="grid min-h-40 flex-1 place-items-center rounded-lg border border-dashed border-line text-sm text-muted">No render from this side</div>}
              </figure>
            </div>
            {list.length > 1 && (
              <div className="flex items-center justify-between gap-2 border-t border-line px-4 py-2">
                <button onClick={() => setOpen((open! - 1 + list.length) % list.length)} className="h-9 rounded-lg border border-line px-3 text-sm font-semibold">
                  ← {name(list[(open! - 1 + list.length) % list.length].view)}
                </button>
                <span className="text-xs text-muted">{open! + 1} of {list.length}</span>
                <button onClick={() => setOpen((open! + 1) % list.length)} className="h-9 rounded-lg border border-line px-3 text-sm font-semibold">
                  {name(list[(open! + 1) % list.length].view)} →
                </button>
              </div>
            )}
          </div>
        </div>
      )}
    </>
  );
}
