"use client";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { getJson, send, type SellerProduct } from "@/lib/api";
import { BellIcon, CheckIcon, CubeIcon } from "../icons";
import QaNotice from "./QaNotice";
import { LoadState, Notice, SellerShell } from "./Steps";

const ORDER = ["queued", "claimed", "cutout", "shape", "texture", "uploaded", "scaling", "qa", "ready"];
// the worker reports "claimed" and "uploaded" too; fold them into the stage the seller sees
const SHOWN: Record<string, string> = { claimed: "cutout", uploaded: "scaling" };

export default function GenerateStep() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const [p, setP] = useState<SellerProduct | null>(null);
  const [error, setError] = useState<Error | null>(null);
  const [tick, setTick] = useState(0);
  const [busy, setBusy] = useState(false);
  const [failure, setFailure] = useState<string | null>(null);

  // poll every 3 s while a job is running; the seller may leave and come back
  useEffect(() => {
    let live = true, timer: ReturnType<typeof setTimeout>;
    const load = async () => {
      try {
        const d = await getJson<SellerProduct>(`/api/seller/products/${id}`);
        if (!live) return;
        setP(d); setError(null);
        if (d.job?.active) timer = setTimeout(load, 3000);
      } catch (e) {
        if (!live) return;
        setError(e as Error);
        if ((e as { status?: number }).status !== 404) timer = setTimeout(load, 5000);  // keep trying through a blip
      }
    };
    load();
    return () => { live = false; clearTimeout(timer); };
  }, [id, tick]);

  if (!p) return <LoadState loading={!error} error={error} onRetry={() => setTick(t => t + 1)} />;

  const job = p.job;
  const act = async (path: string) => {
    setBusy(true); setFailure(null);
    try { setP(await send<SellerProduct>("POST", `/api/seller/products/${p.id}/${path}`)); setTick(t => t + 1); }
    catch (e) { setFailure((e as Error).message); }
    setBusy(false);
  };

  if (!job) {
    return (
      <SellerShell current="generate" product={p} title="3D model" sub="Step 3 of 4.">
        <div className="rounded-2xl bg-surface p-8 text-center ring-1 ring-inset ring-card-line">
          <p className="font-semibold">Nothing has been generated yet</p>
          <p className="mt-1 text-sm text-muted">Add the four side photos, then start the 3D model from the photos step.</p>
          <Link href={`/seller/${p.id}/photos`} className="mt-4 inline-grid h-12 place-items-center rounded-xl bg-brand px-5 text-sm font-bold text-white">Go to photos</Link>
        </div>
      </SellerShell>
    );
  }

  const shownState = SHOWN[job.state] ?? job.state;
  const at = ORDER.indexOf(job.state);
  const retake = job.state === "needs_retake";
  const flagged = p.status === "needs_action" && p.qa?.decision === "flag";
  const ready = job.state === "ready" && !flagged, failed = job.state === "failed";
  const finished = job.state === "ready" || retake;
  const photos = p.photos.filter(x => x.url).length;
  const heading = ready ? "Your 3D model is ready" : failed ? "The 3D model was not made" : retake ? "One photo needs retaking"
    : flagged ? "Please check the size" : "Building your 3D model";
  const line = !job.active ? null
    : job.state === "queued" ? (job.queue_position && job.queue_position > 1 ? `Number ${job.queue_position} in the queue` : "Next in the queue")
    : `About 10 to 25 min${job.auto_attempt > 0 ? ` · automatic retry ${job.auto_attempt} of ${job.max_auto}` : ""}`;

  return (
    <SellerShell current="generate" product={p} title="3D model">
      {failure && <Notice tone="error">{failure}</Notice>}
      {error && <Notice tone="warn">Connection lost. Trying again…</Notice>}
      {job.active && !p.worker_online && (
        <Notice tone="warn">
          <b>The 3D generator is offline.</b> Your job is safe in the queue and starts as soon as the generator is back.
          If you run the generator yourself, open the Colab worker notebook and start it.
        </Notice>
      )}

      <QaNotice p={p} busy={busy} onConfirmSize={() => act("confirm-size")} />

      <section className="rounded-3xl bg-[#15171d] px-5 pb-6 pt-4 text-white sm:px-8">
        <div className="flex h-11 items-center">
          {job.active && <button onClick={() => act("cancel")} disabled={busy} className="text-[15px] font-semibold text-white/90 hover:text-white">Cancel</button>}
        </div>
        <BuildBox moving={job.active} />
        <h2 className="mt-5 text-[26px] font-extrabold leading-tight" aria-live="polite">{heading}</h2>
        {line && <p className="mt-1 text-sm text-white/65">{line}</p>}

        <ol className="mt-5 divide-y divide-white/10" aria-live="polite">
          <Row state="done" label={`${photos} photos`} right="Done" />
          {ROWS.map(r => {
            const last = Math.max(...r.keys.map(k => ORDER.indexOf(k)));
            const now = !finished && !failed && r.keys.includes(shownState) && job.state !== "queued";
            const done = finished || (!failed && !now && at > last);
            return <Row key={r.label} state={done ? "done" : now ? "now" : "wait"} label={r.label} right={done ? "Done" : now ? `${job.progress}%` : ""} />;
          })}
        </ol>

        {job.active && (
          <ul className="mt-5 space-y-3 text-[15px] text-white/85">
            <li className="flex items-center gap-3"><BellIcon size={20} className="shrink-0" />You can leave. It keeps building.</li>
            <li className="flex items-center gap-3"><CubeIcon size={20} className="shrink-0 text-[#7be0b0]" />
              <span>A size and shape that pass show <b className="text-[#7be0b0]">Checked</b>.</span></li>
          </ul>
        )}

        {failed && (
          <p className="mt-5 rounded-2xl bg-white/10 p-4 text-sm">
            <b>{job.error === "Cancelled by the seller" ? "You cancelled this job." : "Something went wrong while generating."}</b>
            {job.error && job.error !== "Cancelled by the seller" && <span className="mt-1 block break-words text-white/70">Details: {job.error}</span>}
            <span className="mt-1 block text-white/85">Your photos are saved. You can try again, or replace a photo first.</span>
          </p>
        )}

        <div className="mt-6 flex flex-col gap-3">
          {ready && <button onClick={() => router.push(`/seller/${p.id}/review`)} className="h-[52px] rounded-2xl bg-brand text-base font-bold text-white hover:bg-brand-dark">Review the model</button>}
          {failed && <button onClick={() => act("generate")} disabled={busy || !p.can_generate} className="h-[52px] rounded-2xl bg-brand text-base font-bold text-white disabled:opacity-50">Try again</button>}
          {failed && <Link href={`/seller/${p.id}/photos`} className="grid h-12 place-items-center rounded-2xl border border-white/30 text-sm font-semibold">Change photos</Link>}
          {(retake || flagged) && <Link href={`/seller/${p.id}/${retake ? "photos" : "review"}`} className="grid h-[52px] place-items-center rounded-2xl bg-brand text-base font-bold text-white hover:bg-brand-dark">{retake ? "Go to photos" : "Review the model"}</Link>}
          {job.active && <Link href="/seller" className="grid h-[52px] place-items-center rounded-2xl bg-brand text-base font-bold text-white hover:bg-brand-dark">Continue</Link>}
          {!job.active && <Link href="/seller" className="grid h-11 place-items-center rounded-xl text-sm font-semibold text-white/70 hover:text-white">Back to my products</Link>}
        </div>
      </section>
    </SellerShell>
  );
}

/** What the seller sees of the worker's stages (jobs.STAGES), after the photos. */
const ROWS = [
  { label: "Shape", keys: ["cutout", "shape"] },
  { label: "Colour and texture", keys: ["texture"] },
  { label: "Real size and quality", keys: ["scaling", "qa"] },
];

function Row({ state, label, right }: { state: "done" | "now" | "wait"; label: string; right: string }) {
  return (
    <li className="flex items-center gap-4 py-4">
      <span className="grid h-7 w-7 shrink-0 place-items-center rounded-full" aria-hidden="true">
        {state === "done" ? <span className="grid h-7 w-7 place-items-center rounded-full bg-[#5fd39a] text-[#15171d]"><CheckIcon size={16} strokeWidth={3} /></span>
          : state === "now" ? <span className="h-7 w-7 animate-spin rounded-full border-[3px] border-white/20 border-t-white" />
          : <span className="h-7 w-7 rounded-full border-[3px] border-white/25" />}
      </span>
      <span className={`flex-1 text-[17px] ${state === "wait" ? "text-white/55" : "font-semibold"}`}>{label}</span>
      <span className={`num text-[15px] ${state === "now" ? "font-bold" : "text-white/65"}`}>{right}</span>
    </li>
  );
}

// fixed dots, the same on the server and in the browser
const DOTS = Array.from({ length: 54 }, (_, i) => {
  const r = (n: number) => ((Math.sin(i * 12.9898 + n * 78.233) * 43758.5453) % 1 + 1) % 1;
  return { x: Math.round(600 + r(1) * 1320) / 10, y: Math.round(460 + r(2) * 1420) / 10, big: r(3) > 0.6, delay: (r(4) * 2).toFixed(1) };
});

/** A wire box filling with points while the model is built. A picture, not data. */
function BuildBox({ moving }: { moving: boolean }) {
  return (
    <svg viewBox="0 0 260 220" className="mx-auto h-48 w-auto" aria-hidden="true">
      <g fill="none" stroke="#fff" strokeOpacity="0.3" strokeWidth="1.5">
        <path d="M50 46 H200 V196 H50 Z" /><path d="M50 46 L90 14 H240 L200 46" /><path d="M240 14 V164 L200 196" />
      </g>
      {DOTS.map((d, i) => (
        <circle key={i} cx={d.x} cy={d.y} r={d.big ? 2.4 : 1.5} fill="#fff" opacity={d.big ? 0.95 : 0.45}
          className={moving ? "motion-safe:animate-pulse" : undefined} style={moving ? { animationDelay: `${d.delay}s` } : undefined} />
      ))}
    </svg>
  );
}
