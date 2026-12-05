"use client";
import { useEffect, useRef, useState } from "react";
import { send, type ListingReading } from "@/lib/api";
import { cm } from "@/lib/format";

type Dim = "length" | "width" | "height";
export type SizeMm = { length_mm: number; width_mm: number; height_mm: number };

const WORD: Record<Dim, string> = { length: "length", width: "width", height: "height" };
const BY: Record<string, string> = { gpt: "GPT", mock: "the built-in text reader (mock mode)", rules: "the built-in text reader" };

/** Listing reader (S3): suggests the real size from the description or a label photo. The seller confirms;
 *  nothing fills the form on its own. */
export default function SizeReader({ title, description, productId, onUse, onConflicts }: {
  title: string; description: string; productId?: number;
  onUse: (size: SizeMm, source: "label" | "typed", finish: string | null) => void;
  onConflicts: (dims: Dim[]) => void;
}) {
  const [label, setLabel] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [r, setR] = useState<ListingReading | null>(null);
  const [used, setUsed] = useState<SizeMm | null>(null);
  const [chosen, setChosen] = useState<Partial<Record<Dim, "label" | "description">>>({});
  const fileRef = useRef<HTMLInputElement>(null);

  useEffect(() => () => { if (preview) URL.revokeObjectURL(preview); }, [preview]);

  const read = async (file: File | null) => {
    setBusy(true); setError(null); setUsed(null); setChosen({});
    const fd = new FormData();
    fd.set("title", title); fd.set("description", description);
    if (productId) fd.set("product_id", String(productId));
    if (file) fd.set("label", file);
    try {
      const res = await send<ListingReading>("POST", "/api/seller/read-listing", fd);
      setR(res);
      onConflicts(res.conflicts.map(c => c.dimension));
    } catch (e) {
      setR(null); setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  const pickLabel = (f: File | undefined) => {
    if (!f) return;
    setLabel(f);
    setPreview(URL.createObjectURL(f));
    read(f);
  };

  const sized = r?.size ?? null;
  const open = r ? r.conflicts.filter(c => !chosen[c.dimension]) : [];

  const apply = (pick: Partial<Record<Dim, "label" | "description">>) => {
    if (!r || !sized) return;
    const size: SizeMm = { length_mm: sized.length_mm, width_mm: sized.width_mm, height_mm: sized.height_mm };
    let fromLabel = sized.source === "label";
    for (const c of r.conflicts) {
      const side = pick[c.dimension];
      if (!side) continue;
      size[`${c.dimension}_mm`] = side === "label" ? c.label_mm : c.description_mm;
      if (side === "description") fromLabel = false;
    }
    onUse(size, fromLabel ? "label" : "typed", r.finish);
    setUsed(size);
  };

  const choose = (d: Dim, side: "label" | "description") => {
    const next = { ...chosen, [d]: side };
    setChosen(next);
    const left = r!.conflicts.filter(c => !next[c.dimension]).map(c => c.dimension);
    onConflicts(left);
    if (!left.length) apply(next);
  };

  const canRead = !!(title.trim() || description.trim());

  return (
    <div className="space-y-3 rounded-xl border border-line bg-page p-3">
      <div className="flex flex-wrap items-center gap-3">
        {preview ? (
          // eslint-disable-next-line @next/next/no-img-element -- a local preview of the seller's own file
          <img src={preview} alt="Your label photo" className="h-12 w-12 flex-none rounded-[10px] border border-line object-cover" />
        ) : (
          <span aria-hidden className="grid h-12 w-12 flex-none place-items-center rounded-[10px] border border-line bg-surface text-lg">📏</span>
        )}
        <div className="min-w-0 flex-1">
          <p className="text-sm font-semibold">Let AI read the size</p>
          <p className="text-xs text-muted">From your description, or a photo of the box or size label. You confirm it before anything is filled in.</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button type="button" onClick={() => read(label)} disabled={busy || (!canRead && !label)}
            className="h-11 rounded-xl border border-line bg-surface px-3 text-sm font-semibold hover:border-ink disabled:opacity-50">
            {busy ? "Reading…" : label ? "Read again" : "Read from description"}
          </button>
          <button type="button" onClick={() => fileRef.current?.click()} disabled={busy}
            className="h-11 rounded-xl border border-line bg-surface px-3 text-sm font-semibold hover:border-ink disabled:opacity-50">
            {label ? "New label photo" : "Add label photo"}
          </button>
          <input ref={fileRef} type="file" accept="image/*" capture="environment" className="sr-only" tabIndex={-1}
            aria-label="Label photo" onChange={e => { pickLabel(e.target.files?.[0]); e.target.value = ""; }} />
        </div>
      </div>

      {error && <p role="alert" className="text-sm text-bad">{error}</p>}

      {r && (
        <div className="space-y-2" aria-live="polite">
          {sized && (
            <div className="flex flex-wrap items-center gap-3 rounded-[10px] bg-surface px-3 py-2">
              <p className="min-w-0 flex-1 text-sm">
                {used ? "Using" : "Found"}{" "}
                <b className="font-mono">{cm((used ?? sized).length_mm)} × {cm((used ?? sized).width_mm)} × {cm((used ?? sized).height_mm)}</b>{" "}
                <span className="text-muted">(length × width × height)</span>{" "}
                {used ? (used.height_mm === sized.height_mm && used.length_mm === sized.length_mm && used.width_mm === sized.width_mm
                  ? (sized.source === "label" ? "from your label" : "from your description") : "as you chose")
                  : (sized.source === "label" ? "on your label" : "in your description")}.
                {sized.source === "description" && r.description?.text && <span className="block text-xs text-muted">Read from “{r.description.text}”.</span>}
              </p>
              {used ? (
                <span className="text-sm font-semibold text-ok-text">✓ Filled in below. Check it against the product.</span>
              ) : !open.length && (
                <button type="button" onClick={() => apply(chosen)}
                  className="h-12 rounded-xl bg-brand px-4 text-sm font-bold text-white hover:bg-brand-dark">Use this size</button>
              )}
            </div>
          )}

          {open.map(c => (
            <div key={c.dimension} className="rounded-[10px] border border-line bg-sunken px-3 py-2">
              <p className="text-sm font-medium">
                Your description says {cm(c.description_mm)} {c.dimension === "height" ? "tall" : WORD[c.dimension]}. The label says {cm(c.label_mm)}. Which is right?
              </p>
              <div className="mt-2 flex flex-wrap gap-2">
                <button type="button" onClick={() => choose(c.dimension, "label")}
                  className="h-11 rounded-xl bg-ink px-4 text-sm font-semibold text-white">{cm(c.label_mm)}, the label</button>
                <button type="button" onClick={() => choose(c.dimension, "description")}
                  className="h-11 rounded-xl border border-ink bg-surface px-4 text-sm font-semibold">{cm(c.description_mm)}, the description</button>
              </div>
            </div>
          ))}

          {r.questions.filter(q => !r.conflicts.length || !q.endsWith("Which is right?")).map(q => (
            <p key={q} className="text-sm text-muted">{q}</p>
          ))}

          <p className="text-xs text-muted">
            Read by {BY[r.source] ?? r.source}.{r.finish && ` The finish sounds like ${r.finish}; it is set when you use the size.`}
            {r.note && <span className="block">Note: {r.note}.</span>}
          </p>
        </div>
      )}
    </div>
  );
}
