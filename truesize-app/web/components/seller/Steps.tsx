"use client";
import Link from "next/link";
import type { ReactNode } from "react";
import { SHOWCASE } from "@/lib/showcase-mode";
import type { SellerProduct } from "@/lib/api";
import { CheckIcon, ChevronIcon } from "../icons";

export type StepKey = "details" | "photos" | "generate" | "review";

const STEPS: { key: StepKey; label: string }[] = [
  { key: "details", label: "Details" },
  { key: "photos", label: "Photos" },
  { key: "generate", label: "3D model" },
  { key: "review", label: "Review" },
];

/** Where each step lives, and whether the seller can open it yet. */
function target(key: StepKey, p: SellerProduct | null): string | null {
  if (!p) return null;
  if (key === "details") return SHOWCASE ? null : `/seller/${p.id}/edit`;
  if (key === "photos") return `/seller/${p.id}/photos`;
  if (key === "generate") return p.job ? `/seller/${p.id}/generate` : null;
  return p.model ? `/seller/${p.id}/review` : null;
}

function done(key: StepKey, p: SellerProduct | null): boolean {
  if (!p) return false;
  if (key === "details") return !!(p.title && p.length_mm && p.width_mm && p.height_mm);
  if (key === "photos") return p.photos.filter(x => x.required).every(x => x.url);
  if (key === "generate") return !!p.model;
  return p.status === "live";
}

export function Steps({ current, product }: { current: StepKey; product: SellerProduct | null }) {
  return (
    <ol className="no-scrollbar flex items-center gap-1 overflow-x-auto rounded-2xl bg-surface px-3 py-3 text-sm ring-1 ring-inset ring-card-line sm:gap-2 sm:px-4">
      {STEPS.map((s, i) => {
        const active = s.key === current, ok = done(s.key, product), href = target(s.key, product);
        const dot = (
          <span className={`grid h-6 w-6 shrink-0 place-items-center rounded-full text-xs font-bold ${
            active ? "bg-ink text-white" : ok ? "bg-ok-soft text-ok-text" : "bg-page text-muted"}`}>
            {ok && !active ? <CheckIcon size={13} /> : i + 1}
          </span>
        );
        const inner = <>{dot}<span className={`whitespace-nowrap ${active ? "font-bold" : ok || href ? "" : "text-muted"}`}>{s.label}</span></>;
        return (
          <li key={s.key} className="flex items-center gap-1 sm:gap-2" aria-current={active ? "step" : undefined}>
            {i > 0 && <ChevronIcon size={14} className="shrink-0 text-line" />}
            {href && !active
              ? <Link href={href} className="flex items-center gap-1.5 rounded-lg px-1 py-0.5 hover:text-ink">{inner}</Link>
              : <span className="flex items-center gap-1.5 px-1 py-0.5">{inner}</span>}
          </li>
        );
      })}
    </ol>
  );
}

export function SellerShell({ current, product, title, sub, children }: {
  current: StepKey; product: SellerProduct | null; title: string; sub?: string; children: ReactNode;
}) {
  return (
    <div className="mx-auto max-w-5xl space-y-3 px-3 py-4 sm:px-4">
      <div className="flex items-center gap-1 text-xs text-muted">
        <Link href="/seller" className="hover:text-ink">My products</Link><ChevronIcon size={12} />
        <span className="truncate text-ink">{product?.title || "New product"}</span>
      </div>
      <Steps current={current} product={product} />
      <div>
        <h1 className="text-[22px] font-extrabold tracking-tight">{title}</h1>
        {sub && <p className="text-sm text-muted">{sub}</p>}
      </div>
      {children}
    </div>
  );
}

export function Notice({ tone = "info", children }: { tone?: "info" | "warn" | "error" | "ok"; children: ReactNode }) {
  const cls = {
    info: "border-info/25 bg-info-soft text-ink",
    warn: "border-line bg-sunken text-ink",
    error: "border-bad/40 bg-surface text-ink",
    ok: "border-ok/25 bg-ok-soft text-ink",
  }[tone];
  return <div role={tone === "error" ? "alert" : "status"} className={`rounded-xl border px-4 py-3 text-sm ${cls}`}>{children}</div>;
}

export function LoadState({ loading, error, onRetry }: { loading: boolean; error: Error | null; onRetry: () => void }) {
  if (loading) return <div className="mx-auto max-w-5xl px-3 py-4 sm:px-4"><div className="skeleton h-64 rounded-xl" /></div>;
  if (!error) return null;
  const notFound = (error as Error & { status?: number }).status === 404;
  return (
    <div className="mx-auto max-w-md px-4 py-20 text-center">
      <h1 className="text-[22px] font-extrabold tracking-tight">{notFound ? "This listing does not exist" : "The listing could not be loaded"}</h1>
      <p className="mt-2 text-sm text-muted">{notFound ? "It may have been deleted." : "The shop server did not answer. Check that it is running, then try again."}</p>
      <div className="mt-5 flex justify-center gap-3">
        {!notFound && <button onClick={onRetry} className="h-12 rounded-xl bg-brand px-5 text-sm font-bold text-white">Try again</button>}
        <Link href="/seller" className="grid h-11 place-items-center rounded-xl border border-line bg-surface px-5 text-sm font-semibold">My products</Link>
      </div>
    </div>
  );
}
