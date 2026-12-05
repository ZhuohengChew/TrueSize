"use client";
import Link from "next/link";
import type { SellerProduct } from "@/lib/api";
import { sizeLine } from "@/lib/format";
import { Notice } from "./Steps";

const BY: Record<string, string> = { gpt: "GPT", mock: "the built-in rules (mock mode)", rules: "the built-in rules" };

/** What the quality check decided, and the one thing the seller must do about it, if anything. */
export default function QaNotice({ p, busy, onConfirmSize, onUseScanSize }: {
  p: SellerProduct; busy?: boolean; onConfirmSize?: () => void; onUseScanSize?: () => void;
}) {
  const qa = p.qa, job = p.job;
  if (!qa) return null;
  const by = <span className="mt-1 block text-xs text-muted">Decided by {BY[qa.source] ?? qa.source}.</span>;

  if (job?.state === "needs_retake" && qa.decision === "retake" && qa.action?.view) {
    return (
      <Notice tone="warn">
        <b>The quality check asks for a new {qa.action.view} photo.</b>
        <span className="mt-1 block">{qa.action.instruction}</span>
        <span className="mt-1 block text-muted">Why: {qa.reason}</span>
        {by}
        <Link href={`/seller/${p.id}/photos`} className="mt-3 inline-grid h-12 place-items-center rounded-xl bg-brand px-5 text-sm font-bold text-white hover:bg-brand-dark">
          Retake the {qa.action.view} photo
        </Link>
      </Notice>
    );
  }
  // the model is a 3D scan at the size it measured: the typed size changes to match it, or the product is scanned again
  if (p.status === "needs_action" && qa.decision === "flag" && p.scan) {
    return (
      <Notice tone="warn">
        <b>Sizes differ</b>
        <span className="mt-1 grid grid-cols-[auto_auto] justify-start gap-x-3 text-sm">
          <span className="text-muted">3D scan</span><span className="num font-semibold">{sizeLine(p.scan.scan_mm)}</span>
          {p.scan.typed_mm && <><span className="text-muted">Typed</span><span className="num font-semibold">{sizeLine(p.scan.typed_mm)}</span></>}
        </span>
        <span className="mt-3 flex flex-wrap gap-2">
          {onUseScanSize && (
            <button onClick={onUseScanSize} disabled={busy} className="h-12 rounded-xl bg-brand px-5 text-sm font-bold text-white hover:bg-brand-dark disabled:opacity-50">
              Use the scan&apos;s size
            </button>
          )}
          <Link href={`/seller/${p.id}/photos`} className="grid h-11 place-items-center rounded-xl border border-line bg-surface px-4 text-sm font-semibold hover:border-ink">Scan again</Link>
        </span>
      </Notice>
    );
  }
  if (p.status === "needs_action" && qa.decision === "flag") {
    return (
      <Notice tone="warn">
        <b>Please check the size you entered.</b>
        <span className="mt-1 block">{qa.action?.reason ?? qa.reason}</span>
        {by}
        <span className="mt-3 flex flex-wrap gap-2">
          <Link href={`/seller/${p.id}/edit`} className="grid h-12 place-items-center rounded-xl bg-brand px-5 text-sm font-bold text-white hover:bg-brand-dark">Correct the size</Link>
          {onConfirmSize && (
            <button onClick={onConfirmSize} disabled={busy} className="h-11 rounded-xl border border-line bg-surface px-4 text-sm font-semibold hover:border-ink disabled:opacity-50">
              The size is correct
            </button>
          )}
        </span>
      </Notice>
    );
  }
  if (job?.active && job.auto_attempt > 0 && qa.decision === "regenerate") {
    return (
      <Notice tone="info">
        <b>The quality check asked for another attempt ({job.auto_attempt} of {job.max_auto}).</b>
        <span className="mt-1 block">{qa.reason}</span>
        {by}
      </Notice>
    );
  }
  const missing = qa.action?.missing_parts ?? [];
  if (missing.length && qa.decision === "publish") {
    return (
      <Notice tone="warn">
        <b>Check these parts before you publish: {missing.join(", ")}.</b>
        <span className="mt-1 block">Your description mentions them, but the quality check could not see them on the model.</span>
        <span className="mt-1 block text-muted">{qa.reason}</span>
        {by}
      </Notice>
    );
  }
  if (qa.reason && (qa.decision === "publish" || qa.decision === "review")) {
    return <p className="text-xs text-muted">Quality check: {qa.reason} Decided by {BY[qa.source] ?? qa.source}.</p>;
  }
  return null;
}
