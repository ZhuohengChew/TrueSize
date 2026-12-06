"use client";
import { useState, type FormEvent } from "react";
import { send, type Badge, type FitResult } from "@/lib/api";
import { SHOWCASE } from "@/lib/showcase-mode";
import { cm } from "@/lib/format";
import { ChevronIcon, CrossCircle, CrossIcon, InfoIcon, RoomIcon, TickCircle } from "./icons";

/** "Will it fit?" (B9). The buyer describes their space in words, or types its numbers. The backend reads it, and its
 *  maths (fit_calc) decides and words the answer from the size measured on this colour's 3D model.
 *  Honest words: "It fits" only when the size was checked (badge "verified"); on a seller's number it "likely fits". */

const field = "h-12 w-full rounded-xl bg-surface px-3.5 text-[15px] outline-none ring-1 ring-inset ring-line focus:ring-ink";
const READ_BY: Record<FitResult["source"], string> = {
  gpt: "Read by GPT", mock: "Read by code rules (practice mode)",
  rules: "Read by code rules: GPT was not available", form: "From the numbers you typed",
};
const AXES = [["width", "Width"], ["depth", "Depth"], ["height", "Height"]] as const;

type Tone = "fits" | "likely" | "no" | "unread";

/** The answer without its first word when the card's title already says it: "Fits." / "Does not fit." */
const detailOf = (answer: string) => answer.replace(/^(Fits\.|Does not fit\.)\s*/, "");

/** space: how the row names the buyer's space, for example "your bedside gap" */
export function fitSummary(r: FitResult, badge: Badge | null, space = "your space") {
  const tone: Tone = r.fits === true ? (badge === "verified" ? "fits" : "likely") : r.fits === false ? "no" : "unread";
  const each = r.spare_mm ? `${cm(r.spare_mm.each_side)} each side` : null;
  const detail = detailOf(r.answer);
  return {
    tone,
    title: { fits: "It fits", likely: "Likely fits", no: "Doesn't fit", unread: "Width not found" }[tone],
    row: { fits: `Fits ${space}`, likely: `Likely fits ${space}`, no: `Doesn't fit ${space}`, unread: "Width not found" }[tone],
    rowSub: tone === "fits" || tone === "likely" ? each : tone === "no" ? detail.split(". ")[0].replace(/\.$/, "") : "Try again",
    detail,
  };
}

const SOFT: Record<Tone, string> = { fits: "bg-ok-soft", likely: "bg-sunken", no: "bg-sunken", unread: "bg-sunken" };

function BigMark({ tone, size }: { tone: Tone; size: number }) {
  if (tone === "fits") return <TickCircle size={size} />;
  if (tone === "likely") return <TickCircle size={size} fill="var(--color-muted)" />;
  if (tone === "no") return <CrossCircle size={size} />;
  return <span className="grid shrink-0 place-items-center rounded-full bg-muted text-white" style={{ width: size, height: size }}><InfoIcon size={size * 0.6} /></span>;
}

/** The fit row on the product page: an action row before a check, the result after one. Opens the fit check. */
export function FitRow({ result, badge, onOpen, space }: { result: FitResult | null; badge: Badge | null; onOpen: () => void; space?: string }) {
  if (!result) {
    return (
      <button onClick={onOpen} className="flex min-h-[60px] w-full items-center gap-3 rounded-[14px] bg-surface px-4 py-2.5 text-left ring-1 ring-inset ring-card-line hover:ring-line">
        <span className="grid h-8 w-8 shrink-0 place-items-center rounded-full bg-brand-soft text-brand-dark"><RoomIcon size={18} /></span>
        <span className="min-w-0 flex-1">
          <span className="block text-[15px] font-bold">Will it fit?</span>
          <span className="block truncate text-[13px] text-muted">Check it against your space</span>
        </span>
        <ChevronIcon size={18} className="shrink-0 text-muted" />
      </button>
    );
  }
  const s = fitSummary(result, badge, space);
  return (
    <button onClick={onOpen} className={`flex min-h-[60px] w-full items-center gap-3 rounded-[14px] px-4 py-2.5 text-left ${SOFT[s.tone]}`}>
      <BigMark tone={s.tone} size={32} />
      {/* the answer above its reason, as in the other rows: side by side, a long gap name squeezed the answer to one
          word a line */}
      <span className="min-w-0 flex-1">
        <span className="block text-[15px] font-bold text-ink">{s.row}</span>
        {s.rowSub && <span className="num block text-[13.5px] text-ink/75">{s.rowSub}</span>}
      </span>
      <ChevronIcon size={18} className="shrink-0 text-muted" />
    </button>
  );
}

/** fromSpace: the answer is for the buyer's saved gap (My room), not for something typed here */
function ResultCard({ r, badge, fromSpace }: { r: FitResult; badge: Badge | null; fromSpace?: string }) {
  const s = fitSummary(r, badge);
  const readAs = AXES.filter(([k]) => r.space_mm[k] != null).map(([k, label]) => `${label.toLowerCase()} ${cm(r.space_mm[k] as number)}`).join(", ");
  // the sum behind the answer, from the backend's own numbers: the side along the gap plus the spare on both sides
  const along = r.turned ? r.product_mm.width : r.product_mm.length;
  const sum = r.fits === true && r.space_mm.width != null
    ? `Needs ${cm(along + 2 * r.clearance_mm)} with ${cm(r.clearance_mm)} spare each side. Your gap is ${cm(r.space_mm.width)}.`
    : `We leave ${cm(r.clearance_mm)} free on each side, at the back and above.`;
  return (
    <div role="status" className={`mt-4 flex flex-col gap-2.5 rounded-[14px] px-4 py-3.5 text-ink ${SOFT[s.tone]}`}>
      <div className="flex items-center gap-3">
        <BigMark tone={s.tone} size={36} />
        <div className="min-w-0">
          <p className="text-[22px] font-extrabold leading-tight tracking-tight">{s.title}</p>
          {s.detail && <p className="num text-sm font-semibold">{s.detail}</p>}
        </div>
      </div>
      <div className={`num space-y-1 border-t pt-2.5 text-[13px] font-medium text-muted ${s.tone === "fits" ? "border-ok/20" : "border-line"}`}>
        <p>{sum}</p>
        {s.tone === "likely" && <p>The size is the seller&apos;s number, so this fit is likely, not checked.</p>}
        <p>{fromSpace ? `For your ${fromSpace} in My room: ${readAs}.` : `${readAs ? `Read as: ${readAs}. ` : ""}${READ_BY[r.source]}.`}</p>
      </div>
    </div>
  );
}

export default function FitCheck({ productId, variantId, badge, result, onResult, fromSpace }: {
  productId: number; variantId: number | null; badge: Badge | null;
  result: FitResult | null; onResult: (r: FitResult | null) => void; fromSpace?: string;
}) {
  const [question, setQuestion] = useState("");
  const [boxes, setBoxes] = useState({ width: "", depth: "", height: "" });
  const [busy, setBusy] = useState(false);
  const [failure, setFailure] = useState<string | null>(null);

  const ask = async (body: object) => {
    setBusy(true); setFailure(null);
    try {
      onResult(await send<FitResult>("POST", `/api/products/${productId}/fit`, { ...body, variant_id: variantId }));
    } catch (e) {
      onResult(null); setFailure((e as Error).message);
    } finally { setBusy(false); }
  };
  const onWords = (e: FormEvent) => {
    e.preventDefault();
    if (!question.trim()) { setFailure("Describe your space first, for example its width and depth."); return; }
    void ask({ question: question.trim() });
  };
  const onBoxes = (e: FormEvent) => {
    e.preventDefault();
    const mm = (v: string) => (v.trim() ? Math.round(Number(v) * 100) / 10 : null);  // cm -> mm
    const space = { width: mm(boxes.width), depth: mm(boxes.depth), height: mm(boxes.height) };
    if (!space.width) { setFailure("Type the width of your space."); return; }
    void ask({ space_mm: space });
  };

  return (
    <section aria-label="Will it fit?">
      <p className="text-sm text-muted">{SHOWCASE ? "Enter your space dimensions to check the measured model." : "Describe your space. We check it against the size measured on this 3D model."}</p>
      {!SHOWCASE && <form onSubmit={onWords} className="mt-3 flex gap-2">
        <label htmlFor="fit-question" className="sr-only">Your space</label>
        <input id="fit-question" value={question} maxLength={300} onChange={e => setQuestion(e.target.value)}
          placeholder="Example: gap is 1.2 m, 60 cm deep" className={field} />
        <button type="submit" disabled={busy}
          className="h-12 shrink-0 rounded-xl bg-brand px-5 text-[15px] font-bold text-white hover:bg-brand-dark disabled:opacity-60">
          {busy ? "Checking…" : "Check"}
        </button>
      </form>}
      <details className="mt-1" open={SHOWCASE || undefined}>
        <summary className={SHOWCASE ? "sr-only" : "flex h-11 cursor-pointer items-center text-sm font-bold text-price"}>Type the numbers instead</summary>
        <form onSubmit={onBoxes} className="grid grid-cols-3 gap-2">
          {AXES.map(([k, label]) => (
            <div key={k}>
              <label htmlFor={`fit-${k}`} className="mb-1 block text-[13px] font-semibold">{label} (cm){k !== "width" && <span className="font-normal text-muted"> · optional</span>}</label>
              <input id={`fit-${k}`} type="number" inputMode="decimal" min="0.1" max="2000" step="0.1" value={boxes[k]}
                onChange={e => setBoxes({ ...boxes, [k]: e.target.value })} className={`${field} num`} />
            </div>
          ))}
          <button type="submit" disabled={busy}
            className="col-span-3 mt-1 h-12 rounded-xl text-[15px] font-bold ring-[1.5px] ring-inset ring-ink hover:bg-page disabled:opacity-60">
            Check these numbers
          </button>
        </form>
      </details>
      {failure && (
        <p role="alert" className="mt-3 flex gap-2 rounded-xl bg-sunken px-3 py-2.5 text-sm">
          <CrossIcon size={18} strokeWidth={2.4} className="mt-px shrink-0 text-bad" />{failure}
        </p>
      )}
      {result && <ResultCard r={result} badge={badge} fromSpace={fromSpace} />}
    </section>
  );
}
