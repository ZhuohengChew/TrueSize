"use client";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useState } from "react";
import { send, useApi, type SellerProduct } from "@/lib/api";
import { cm, pct, sizeLine } from "@/lib/format";
import HoldButton from "../HoldButton";
import ModelStage from "../ModelStage";
import Sheet from "../Sheet";
import { BadgeTag } from "../TrustBadge";
import { Swatch } from "./ColourPicker";
import { colourState } from "./ColourStep";
import QaNotice from "./QaNotice";
import SidePhotos from "./SidePhotos";
import { LoadState, Notice, SellerShell } from "./Steps";

type Event = { id: number; agent: string; decision: string; at: string; job_id: number | null };
const WHO: Record<string, string> = { pipeline: "System", seller: "You", qa_agent: "QA agent", listing_reader: "Listing reader", capture_copilot: "Capture copilot", fit_assistant: "Fit assistant", size_check: "Size check", scan: "3D scan" };

function Timeline({ id, version }: { id: number; version: string }) {
  const { data } = useApi<{ items: Event[] }>(`/api/seller/products/${id}/timeline?v=${version}`);
  if (!data?.items.length) return null;
  return (
    <section className="rounded-2xl bg-surface p-4 ring-1 ring-inset ring-card-line">
      <h2 className="text-[17px] font-bold">What happened</h2>
      <ol className="mt-3 space-y-2 border-l-2 border-line pl-4">
        {data.items.slice(-12).map(e => (
          <li key={e.id} className="relative text-sm">
            <span className="absolute -left-[21px] top-1.5 h-2 w-2 rounded-full bg-ink" />
            <span className="font-semibold">{WHO[e.agent] ?? e.agent}:</span> {e.decision}
            <span className="ml-2 text-xs text-muted">{new Date(e.at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}</span>
          </li>
        ))}
      </ol>
    </section>
  );
}

/** Each colour has its own model and quality check. Nothing reaches buyers without the seller's click. */
function Colours({ p, live, busy, onPublish }: { p: SellerProduct; live: boolean; busy: boolean; onPublish: () => void }) {
  const waiting = p.colours.filter(c => c.status === "review" && !c.simulated).length;
  return (
    <section className="rounded-2xl bg-surface p-4 ring-1 ring-inset ring-card-line">
      <h2 className="text-[17px] font-bold">Colours</h2>
      <p className="mt-1 text-sm text-muted">
        {p.colours.length
          ? `Each colour has its own 3D model and quality check. ${live ? "A new colour goes live when you publish it." : "Checked colours go live when you publish the listing."}`
          : "Sell this product in more colours. Each colour gets its own photos and 3D model."}
      </p>
      <ul className="mt-2 divide-y divide-line">
        {p.colour_name && (
          <li className="flex items-center gap-3 py-2">
            <Swatch hex={p.colour_hex} />
            <div className="min-w-0 flex-1">
              <p className="text-sm font-semibold">{p.colour_name}</p>
              <p className="text-xs text-muted">Your first photos{live ? " · Shown to buyers" : ""}</p>
            </div>
            <Link href={`/seller/${p.id}/edit`} className="text-xs font-semibold text-price">Edit</Link>
          </li>
        )}
        {p.colours.map(c => (
          <li key={c.id}>
            <Link href={`/seller/${p.id}/colours/${c.id}`} className="flex items-center gap-3 py-2 hover:bg-page">
              <Swatch hex={c.colour_hex} />
              <div className="min-w-0 flex-1">
                <p className="text-sm font-semibold">{c.name}</p>
                <p className="text-xs text-muted">{colourState(c, live)}</p>
              </div>
              {c.badge && !c.simulated && <BadgeTag badge={c.badge} small />}
              <span aria-hidden className="text-muted">›</span>
            </Link>
          </li>
        ))}
      </ul>
      {live && waiting > 0 && (
        <button onClick={onPublish} disabled={busy} className="mt-2 h-12 w-full rounded-xl bg-brand text-sm font-bold text-white hover:bg-brand-dark disabled:opacity-50">
          Publish {waiting} new colour{waiting > 1 ? "s" : ""}
        </button>
      )}
      <Link href={`/seller/${p.id}/colours/new`} className="mt-2 grid h-11 place-items-center rounded-xl border border-line text-sm font-semibold hover:border-ink">
        + Add a colour
      </Link>
    </section>
  );
}

export default function ReviewStep() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const { data, error, loading, reload } = useApi<SellerProduct>(`/api/seller/products/${id}`);
  const [fresh, setFresh] = useState<SellerProduct | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [failure, setFailure] = useState<string | null>(null);
  const [confirm, setConfirm] = useState<"regenerate" | "delete" | null>(null);
  const p = fresh ?? data;
  if (!p) return <LoadState loading={loading} error={error} onRetry={reload} />;

  const act = async (name: string, path: string, body?: object) => {
    setBusy(name); setFailure(null);
    try { const d = await send<SellerProduct>("POST", `/api/seller/products/${p.id}/${path}`, body); setFresh(d); setBusy(null); return d; }
    catch (e) { setFailure((e as Error).message); setBusy(null); return null; }
  };

  if (!p.model) {
    return (
      <SellerShell current="review" product={p} title="Review" sub="Step 4 of 4.">
        <div className="rounded-2xl bg-surface p-8 text-center ring-1 ring-inset ring-card-line">
          <p className="font-semibold">There is no 3D model to review yet</p>
          <Link href={p.job ? `/seller/${p.id}/generate` : `/seller/${p.id}/photos`} className="mt-4 inline-grid h-12 place-items-center rounded-xl bg-brand px-5 text-sm font-bold text-white">
            {p.job ? "View progress" : "Go to photos"}
          </Link>
        </div>
      </SellerShell>
    );
  }

  const m = p.model, qa = p.qa, live = p.status === "live", generating = !!p.job?.active;
  const scan = p.scan; // the model is the seller's LiDAR scan: no photos to compare, nothing for the AI to fix
  const useScanSize = async () => {
    if (!scan) return;
    const [l, w, h] = scan.scan_mm;
    setBusy("scan-size"); setFailure(null);
    try { setFresh(await send<SellerProduct>("PATCH", `/api/seller/products/${p.id}`, { length_mm: l, width_mm: w, height_mm: h, size_source: "scan" })); }
    catch (e) { setFailure((e as Error).message); }
    setBusy(null);
  };
  const ratiosKnown = qa?.wl_error != null && qa?.hl_error != null;
  const compare = p.photos.filter(x => x.url);
  const ok = (v: boolean) => (v ? "text-ok-text" : "text-ink");

  return (
    <SellerShell current="review" product={p}
      title={live ? "This listing is live" : "Check the 3D model"}
      sub={live ? "Buyers can see it and place it in their room." : "Step 4 of 4. Nothing goes live until you publish."}>
      {failure && <Notice tone="error">{failure}</Notice>}
      {p.simulated && (
        <Notice tone="warn"><b>Sample model.</b> This was made by the test generator, which returns a stored sample whatever the photos are. It is not built from your photos. Run the Colab worker for a real model.</Notice>
      )}
      <QaNotice p={p} busy={!!busy} onConfirmSize={() => act("confirm", "confirm-size")} onUseScanSize={useScanSize} />
      {generating && <Notice tone="info">A new 3D model is being generated. This one stays until the new one is ready. <Link href={`/seller/${p.id}/generate`} className="font-semibold underline">View progress</Link></Notice>}

      <div className="grid gap-3 md:grid-cols-[minmax(0,1.15fr)_minmax(0,1fr)]">
        <section className="rounded-2xl bg-surface p-3 ring-1 ring-inset ring-card-line">
          <div className="relative aspect-square overflow-hidden rounded-xl bg-page">
            <ModelStage key={m.glb_url} src={m.glb_url} iosSrc={m.usdz_url} alt={`3D model of ${p.title}`} names={["Length", "Width", "Height"]} checked={p.badge === "verified"} rulerOn />
          </div>
          <div className="mt-3 flex flex-wrap items-center justify-between gap-2">
            <p className="text-sm text-muted">Is the front facing you when the model stops turning?</p>
            <div className="flex gap-2">
              <button onClick={() => act("turn", "orient", { steps: -1 })} disabled={!!busy} className="h-9 rounded-xl border border-line px-3 text-sm font-semibold hover:border-ink disabled:opacity-50">↺ Turn left</button>
              <button onClick={() => act("turn", "orient", { steps: 1 })} disabled={!!busy} className="h-9 rounded-xl border border-line px-3 text-sm font-semibold hover:border-ink disabled:opacity-50">Turn right ↻</button>
            </div>
          </div>
          <Link href={`/seller/${p.id}/refine`}
            className="mt-3 flex items-center gap-3 rounded-lg border-2 border-brand bg-brand-soft px-4 py-3 hover:bg-white">
            <span className="grid h-10 w-10 shrink-0 place-items-center rounded-full bg-brand text-lg font-bold text-white" aria-hidden>✦</span>
            <span className="min-w-0 flex-1">
              <span className="block text-sm font-bold text-brand">{scan ? "Scan not clean? Fix it with AI" : "Something wrong? Fix the model with AI"}</span>
              <span className="block text-xs text-muted">{scan
                ? "Say what to fix: a hole, a bit of the table, loose pieces, a rough patch. Codex can write a fix for anything else."
                : "Tap the part, say what to change in your own words, paste a close-up photo. Opens in a full page."}</span>
            </span>
            <span aria-hidden className="text-xl text-brand">›</span>
          </Link>
          {p.edits.length > 0 && <p className="mt-2 text-xs text-muted">Edited by you: {p.edits.join(", ")}. Buyers see this on the badge.</p>}
        </section>

        <div className="space-y-3">
          <section className="rounded-2xl bg-surface p-4 ring-1 ring-inset ring-card-line">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-[17px] font-bold">Size check</h2>
              {p.badge && <BadgeTag badge={p.badge} stamp />}
            </div>
            <dl className="mt-3 grid grid-cols-3 gap-2">
              {([["Length", m.length_mm], ["Width", m.width_mm], ["Height", m.height_mm]] as const).map(([k, v]) => (
                <div key={k} className="rounded-xl bg-page px-3 py-2"><dt className="text-[12.5px] text-muted">{k}</dt><dd className="text-lg font-bold leading-tight">{cm(v)}</dd></div>
              ))}
            </dl>
            {scan && (
              <table className="mt-3 w-full text-sm">
                <tbody className="divide-y divide-line">
                  <tr><td className="py-2 text-muted">3D scan (LiDAR)</td><td className="num py-2 text-right font-semibold">{sizeLine(scan.scan_mm)}</td></tr>
                  <tr><td className="py-2 text-muted">Typed</td>
                    <td className={`num py-2 text-right font-semibold ${scan.match === true ? "text-ok-text" : scan.match === false ? "text-bad" : ""}`}>{scan.typed_mm ? sizeLine(scan.typed_mm) : "n/a"}</td></tr>
                </tbody>
              </table>
            )}
            {scan && <p className="mt-2 text-xs text-muted">Limit for “Checked”: each side within {Math.round(scan.tolerance * 100)}% of the scan.</p>}
            {qa && !scan && (
              <table className="mt-3 w-full text-sm">
                <tbody className="divide-y divide-line">
                  <tr><td className="py-2 text-muted">Width to length, before fitting</td>
                    <td className={`py-2 text-right font-semibold tabular-nums ${ratiosKnown ? ok(Math.abs(qa.wl_error!) <= qa.tolerance) : ""}`}>{ratiosKnown ? pct(qa.wl_error!) : "n/a"}</td></tr>
                  <tr><td className="py-2 text-muted">Height to length, before fitting</td>
                    <td className={`py-2 text-right font-semibold tabular-nums ${ratiosKnown ? ok(Math.abs(qa.hl_error!) <= qa.tolerance) : ""}`}>{ratiosKnown ? pct(qa.hl_error!) : "n/a"}</td></tr>
                  <tr><td className="py-2 text-muted">Outline match with your photos</td>
                    <td className={`py-2 text-right font-semibold tabular-nums ${qa.mean_iou != null ? ok(qa.mean_iou >= qa.min_iou) : ""}`}>{qa.mean_iou != null ? `${Math.round(qa.mean_iou * 100)}%` : "not scored"}</td></tr>
                </tbody>
              </table>
            )}
            {qa && !scan && <p className="mt-2 text-xs text-muted">Limits for “Checked”: proportions within {Math.round(qa.tolerance * 100)}%, outline match {Math.round(qa.min_iou * 100)}% or more. {qa.summary}</p>}
          </section>

          <Colours p={p} live={live} busy={!!busy} onPublish={() => act("publish-colours", "publish-colours")} />

          <section className="space-y-2 rounded-2xl bg-surface p-4 ring-1 ring-inset ring-card-line">
            {live ? (
              <>
                <Link href={`/product/${p.id}`} className="grid h-12 w-full place-items-center rounded-xl bg-brand text-base font-bold text-white hover:bg-brand-dark">View as a buyer</Link>
                <button onClick={() => act("unpublish", "unpublish")} disabled={!!busy} className="h-11 w-full rounded-xl border border-line text-sm font-semibold disabled:opacity-50">Take offline</button>
              </>
            ) : (
              <HoldButton onConfirm={async () => { if (await act("publish", "publish")) router.refresh(); }} disabled={!!busy || generating}
                className="h-12 w-full rounded-xl bg-brand text-base font-bold text-white hover:bg-brand-dark disabled:opacity-50">
                {busy === "publish" ? "Publishing…" : "Hold to publish"}
              </HoldButton>
            )}
            <div className="grid grid-cols-2 gap-2">
              <Link href={`/seller/${p.id}/edit`} className="grid h-11 place-items-center rounded-xl border border-line text-sm font-semibold hover:border-ink">Edit details or size</Link>
              <Link href={`/seller/${p.id}/photos`} className="grid h-11 place-items-center rounded-xl border border-line text-sm font-semibold hover:border-ink">{scan ? "Scan again" : "Change photos"}</Link>
            </div>
            {!scan && <button onClick={() => setConfirm("regenerate")} disabled={!!busy || generating} className="h-11 w-full rounded-xl border border-line text-sm font-semibold hover:border-ink disabled:opacity-50">
              Model looks wrong? Generate again
            </button>}
            <button onClick={() => setConfirm("delete")} disabled={!!busy} className="h-9 w-full text-xs font-semibold text-muted hover:text-ink">Delete this listing</button>
          </section>
        </div>
      </div>

      {!scan && <section className="rounded-2xl bg-surface p-4 ring-1 ring-inset ring-card-line">
        <h2 className="text-[17px] font-bold">Compare with your photos</h2>
        <p className="mt-1 text-sm text-muted">Each photo beside the model seen from the same side. Look for a missing part, a wrong outline or a wrong colour.</p>
        <SidePhotos photos={compare} renders={p.renders} iou={p.iou} />
      </section>}

      <Timeline id={p.id} version={`${p.status}-${m.glb_url}`} />

      <Sheet open={confirm === "regenerate"} onClose={() => setConfirm(null)} title="Generate the 3D model again?">
        <p className="text-sm">The same photos are used with a different random start, which often fixes a wrong shape. It takes about 10 to 25 minutes.</p>
        <p className="mt-2 text-sm text-muted">{live ? "The listing goes offline while the new model is made, and stays offline until you publish again." : "The current model stays until the new one is ready."}</p>
        <div className="mt-4 flex gap-2">
          <button onClick={() => setConfirm(null)} className="h-11 flex-1 rounded-xl border border-line text-sm font-semibold">Keep this model</button>
          <button onClick={async () => { setConfirm(null); if (await act("regenerate", "regenerate")) router.push(`/seller/${p.id}/generate`); }} className="h-12 flex-1 rounded-xl bg-brand text-sm font-bold text-white">Generate again</button>
        </div>
      </Sheet>
      <Sheet open={confirm === "delete"} onClose={() => setConfirm(null)} title="Delete this listing?">
        <p className="text-sm">“{p.title}”, its photos and its 3D model will be removed for good. This cannot be undone.</p>
        <div className="mt-4 flex gap-2">
          <button onClick={() => setConfirm(null)} className="h-11 flex-1 rounded-xl border border-line text-sm font-semibold">Keep listing</button>
          <HoldButton onConfirm={async () => {
            setConfirm(null); setBusy("delete");
            try { await send("DELETE", `/api/seller/products/${p.id}`); router.push("/seller"); }
            catch (e) { setFailure((e as Error).message); setBusy(null); }
          }} className="h-11 flex-1 rounded-xl bg-ink text-sm font-bold text-white">Hold to delete</HoldButton>
        </div>
      </Sheet>
    </SellerShell>
  );
}
