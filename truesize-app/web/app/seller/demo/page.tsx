"use client";
import Link from "next/link";
import { Suspense, useCallback, useEffect, useRef, useState, type ReactNode } from "react";
import { useSearchParams } from "next/navigation";
import ModelStage, { type ViewerElement } from "@/components/ModelStage";
import HoldButton from "@/components/HoldButton";
import { BadgeTag } from "@/components/TrustBadge";
import { CheckIcon, TurnIcon, ChevronIcon, CloseIcon } from "@/components/icons";
import { rm, sizeLine } from "@/lib/format";
import type { Badge } from "@/lib/api";
import demo from "@/public/demo/pitcher/demo.json";

/** Seller demo for the pitch: the pitcher's listing from details to live, with no backend and no waiting.
 *  Every model, picture, badge and chat line is a real saved result (tools/export_demo.py writes them); the page
 *  only plays them back in order, so a 10-minute GPU build or fix shows at once. Arrow keys or a presenter
 *  clicker move between steps; ?step=N opens a step directly. */

const BASE = "/demo/pitcher/";
const SIDES = ["front", "left", "back", "right"] as const;
type Side = (typeof SIDES)[number];
type StageKey = "generated" | "turned" | "fixed";
type Stage = {
  job_id: number; turns: number; glb: string; badge: string; outline_match: number | null;
  final_mm: number[]; renders: Record<Side, string>;
};
const P = demo.product;
const V = demo.versions as Record<StageKey, Stage>;
const url = (f: string) => BASE + f;
const size: [number, number, number] = [P.size_mm.length, P.size_mm.width, P.size_mm.height];
const pctOf = (x: number | null) => (x == null ? "–" : `${Math.round(x * 100)}%`);

const STEPS = [
  { key: "details", title: "Add a new product", group: "Details", note: "The seller's normal listing: name, price, description and the real size." },
  { key: "photos", title: "Add 4 photos", group: "Photos", note: "Four sides from a phone. The capture copilot checks each photo before any GPU time is used." },
  { key: "build", title: "3D model built", group: "3D model", note: "Built on the Colab GPU from the 4 photos, then fitted to the stated size. Replay of the real run." },
  { key: "review", title: "Check the model", group: "Review", note: "The model is compared with each photo. It faces a different way, so the size check cannot confirm it." },
  { key: "turned", title: "Turn it to match", group: "Review", note: "One quarter turn, no GPU. The outline now matches the photos and the size is checked." },
  { key: "chat", title: "Tell the AI what's wrong", group: "Review", note: "The shape is right, but the face is missing. The seller says so in plain words." },
  { key: "compare", title: "Before and after", group: "Review", note: "The surface painted again from the 4 photos. Size and shape stay locked." },
  { key: "publish", title: "Publish", group: "Review", note: "The seller approves. Nothing goes live without them." },
] as const;
const GROUPS = ["Details", "Photos", "3D model", "Review"];

export default function Page() {
  return <Suspense fallback={null}><SellerDemo /></Suspense>;
}

function SellerDemo() {
  const params = useSearchParams();
  const [step, setStep] = useState(() => {
    const n = Number(params.get("step"));
    return n >= 1 && n <= STEPS.length ? n - 1 : 0;
  });
  const [live, setLive] = useState(false);

  // warm the browser cache so every model opens at once
  useEffect(() => { Object.values(V).forEach(v => fetch(url(v.glb)).catch(() => {})); }, []);

  const go = useCallback((d: number) => setStep(s => Math.max(0, Math.min(STEPS.length - 1, s + d))), []);
  useEffect(() => {
    const key = (e: KeyboardEvent) => {
      if ((e.target as HTMLElement)?.closest("input, textarea")) return;
      if (e.key === "ArrowRight" || e.key === "PageDown") go(1);
      if (e.key === "ArrowLeft" || e.key === "PageUp") go(-1);
    };
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  }, [go]);
  useEffect(() => { window.history.replaceState(null, "", `?step=${step + 1}`); }, [step]);

  const s = STEPS[step];
  return (
    <div className="mx-auto w-full max-w-6xl px-4 pb-32 pt-4 sm:px-6">
      <div className="flex items-center gap-2 text-sm text-muted">
        <Link href="/seller" className="hover:text-ink hover:underline">My products</Link><ChevronIcon size={14} /><span className="truncate text-ink">{P.title}</span>
        <span className="ml-auto rounded-md bg-sunken px-2 py-0.5 text-[11.5px] font-semibold">Replay of a real run</span>
      </div>
      <ol className="mt-3 flex flex-wrap items-center gap-2 text-sm">
        {GROUPS.map((g, i) => {
          const now = GROUPS.indexOf(s.group);
          return (
            <li key={g} className="flex items-center gap-2">
              <span className={`grid h-6 w-6 place-items-center rounded-full text-xs font-bold ${i < now ? "bg-ok text-white" : i === now ? "bg-ink text-white" : "bg-sunken text-muted"}`}>
                {i < now ? <CheckIcon size={13} strokeWidth={3} /> : i + 1}
              </span>
              <span className={i === now ? "font-bold" : "text-muted"}>{g}</span>
              {i < GROUPS.length - 1 && <span className="mx-1 h-px w-6 bg-line" />}
            </li>
          );
        })}
      </ol>
      <h1 className="mt-4 text-[22px] font-extrabold tracking-tight">{s.title}</h1>
      <p className="mt-1 max-w-3xl text-sm text-muted">{s.note}</p>

      <div className="mt-4">
        {s.key === "details" && <Details />}
        {s.key === "photos" && <Photos />}
        {s.key === "build" && <Build />}
        {s.key === "review" && <Review stage="generated" onTurn={() => go(1)} />}
        {s.key === "turned" && <Review stage="turned" turned />}
        {s.key === "chat" && <Chat />}
        {s.key === "compare" && <Compare />}
        {s.key === "publish" && <Publish live={live} onLive={() => setLive(true)} />}
      </div>

      <nav className="fixed inset-x-0 bottom-0 z-40 border-t border-line bg-surface/95 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center gap-3 px-4 py-3 sm:px-6">
          <button onClick={() => go(-1)} disabled={step === 0} className="h-11 rounded-xl border border-line px-4 text-sm font-semibold disabled:opacity-40">Back</button>
          <div className="flex flex-1 justify-center gap-1.5">
            {STEPS.map((x, i) => (
              <button key={x.key} onClick={() => setStep(i)} aria-label={`Step ${i + 1}: ${x.title}`}
                className={`h-2.5 rounded-full transition-all ${i === step ? "w-7 bg-brand" : i < step ? "w-2.5 bg-ink/50" : "w-2.5 bg-line"}`} />
            ))}
          </div>
          {step < STEPS.length - 1
            ? <button onClick={() => go(1)} className="h-11 rounded-xl bg-brand px-5 text-sm font-bold text-white">Next</button>
            : <Link href="/" className="h-11 content-center rounded-xl bg-ink px-5 text-sm font-bold text-white">Go to the shop</Link>}
        </div>
      </nav>
    </div>
  );
}

function Card({ children, className = "" }: { children: ReactNode; className?: string }) {
  return <section className={`rounded-xl border border-card-line bg-surface p-4 sm:p-5 ${className}`}>{children}</section>;
}

function Field({ label, value, wide }: { label: string; value: ReactNode; wide?: boolean }) {
  return (
    <label className={`block ${wide ? "sm:col-span-2" : ""}`}>
      <span className="text-sm font-semibold">{label}</span>
      <div className="mt-1 rounded-lg border border-line bg-surface px-3 py-2.5 text-[15px]">{value}</div>
    </label>
  );
}

function Details() {
  return (
    <div className="grid gap-4 lg:grid-cols-[1fr_340px]">
      <Card>
        <div className="grid gap-4 sm:grid-cols-2">
          <Field label="Product name" value={P.title} wide />
          <Field label="Category" value={P.category} />
          <Field label="Price (RM)" value={rm(P.price)} />
          <Field label="Description" value={<p className="leading-relaxed">{P.description}</p>} wide />
          <Field label="Colour name" value={P.colour_name} />
          <Field label="Finish" value="Shiny plastic or paint (glossy glaze)" />
        </div>
        <h3 className="mt-6 text-sm font-bold">Real size</h3>
        <div className="mt-2 grid grid-cols-3 gap-3">
          <Field label="Length" value={`${(P.size_mm.length / 10).toFixed(1)} cm`} />
          <Field label="Width" value={`${(P.size_mm.width / 10).toFixed(1)} cm`} />
          <Field label="Height" value={`${(P.size_mm.height / 10).toFixed(1)} cm`} />
        </div>
      </Card>
      <Card className="h-fit">
        <p className="text-xs font-bold uppercase tracking-wide text-muted">Listing reader</p>
        <p className="mt-2 text-sm">Your description says <b>29 cm high × 20 cm wide</b>. That matches the size you typed.</p>
        <p className="mt-3 flex items-center gap-2 text-sm font-semibold text-ok-text"><CheckIcon size={16} strokeWidth={3} />Size is ready for the 3D model</p>
      </Card>
    </div>
  );
}

function Photos() {
  return (
    <Card>
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        {SIDES.map(side => (
          <figure key={side}>
            <img src={url(demo.photos[side])} alt={`${side} photo`} className="aspect-[3/4] w-full rounded-lg object-cover" />
            <figcaption className="mt-1.5 flex items-center justify-between text-sm">
              <span className="font-semibold capitalize">{side}</span>
              <span className="flex items-center gap-1 text-ok-text"><CheckIcon size={14} strokeWidth={3} />Good</span>
            </figcaption>
          </figure>
        ))}
      </div>
      <p className="mt-4 rounded-lg bg-ok-soft px-3 py-2 text-sm"><b>Capture copilot:</b> all 4 sides are sharp, the whole product is in frame, and the light is even.</p>
    </Card>
  );
}

function Build() {
  const rows = [
    ["Photos sent to the GPU worker", "Colab, free GPU"],
    ["Background removed from each photo", "4 cut-outs"],
    ["3D shape from the 4 views", "Hunyuan3D"],
    ["Surface painted from the photos", "Hunyuan3D Paint"],
    ["Fitted to the stated size", sizeLine(size)],
  ];
  return (
    <div className="grid gap-4 lg:grid-cols-[1fr_1fr]">
      <Card>
        <ol className="space-y-3">
          {rows.map(([t, d]) => (
            <li key={t} className="flex items-start gap-3">
              <span className="mt-0.5 grid h-6 w-6 shrink-0 place-items-center rounded-full bg-ok text-white"><CheckIcon size={13} strokeWidth={3} /></span>
              <div><p className="text-sm font-semibold">{t}</p><p className="text-sm text-muted">{d}</p></div>
            </li>
          ))}
        </ol>
        <p className="mt-5 text-sm text-muted">On a free GPU this takes about 10 minutes. The seller can leave the page; the job keeps running.</p>
      </Card>
      <Card className="p-0 sm:p-0">
        <div className="h-[380px]"><ModelStage src={url(V.generated.glb)} alt="Generated 3D model" names={["Length", "Width", "Height"]} /></div>
      </Card>
    </div>
  );
}

/** The seller's photos next to the model seen from the same side; a click shows the pair large. */
function PhotoPairs({ stage, compare }: { stage: StageKey; compare?: StageKey }) {
  const [open, setOpen] = useState<Side | null>(null);
  const cols = compare ? 3 : 2;
  return (
    <>
      <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
        {SIDES.map(side => (
          <button key={side} onClick={() => setOpen(side)} className="text-left">
            <div className={`grid gap-1 ${cols === 3 ? "grid-cols-3" : "grid-cols-2"}`}>
              <img src={url(demo.photos[side])} alt="" className="aspect-square w-full rounded-md object-cover" />
              {compare && <img src={url(V[compare].renders[side])} alt="" className="aspect-square w-full rounded-md object-cover" />}
              <img src={url(V[stage].renders[side])} alt="" className="aspect-square w-full rounded-md object-cover" />
            </div>
            <p className="mt-1 text-sm font-semibold capitalize">{side}</p>
          </button>
        ))}
      </div>
      {open && (
        <div className="fixed inset-0 z-[70] grid place-items-center bg-black/70 p-4" onClick={() => setOpen(null)} role="dialog" aria-modal="true">
          <div className="w-full max-w-5xl rounded-xl bg-surface p-4" onClick={e => e.stopPropagation()}>
            <div className="mb-3 flex items-center justify-between">
              <h3 className="font-bold"><span className="capitalize">{open}</span>: your photo and the 3D model</h3>
              <button onClick={() => setOpen(null)} className="grid h-9 w-9 place-items-center rounded-lg border border-line" aria-label="Close"><CloseIcon size={18} /></button>
            </div>
            <div className={`grid gap-3 ${cols === 3 ? "grid-cols-3" : "grid-cols-2"}`}>
              <Big src={url(demo.photos[open])} label="Your photo" />
              {compare && <Big src={url(V[compare].renders[open])} label="Before" />}
              <Big src={url(V[stage].renders[open])} label={compare ? "After" : "3D model"} />
            </div>
          </div>
        </div>
      )}
    </>
  );
}

function Big({ src, label }: { src: string; label: string }) {
  return <figure><img src={src} alt={label} className="aspect-square w-full rounded-lg bg-[#ebebeb] object-contain" /><figcaption className="mt-1 text-center text-sm font-semibold">{label}</figcaption></figure>;
}

function Review({ stage, turned, onTurn }: { stage: StageKey; turned?: boolean; onTurn?: () => void }) {
  const v = V[stage];
  return (
    <div className="grid gap-4 lg:grid-cols-[1.1fr_1fr]">
      <Card className="p-0 sm:p-0">
        <div className="h-[420px]"><ModelStage key={v.glb} src={url(v.glb)} alt="3D model" names={["Length", "Width", "Height"]} checked={v.badge === "verified"} /></div>
      </Card>
      <div className="space-y-4">
        <Card>
          <div className="flex items-center justify-between gap-3">
            <p className="text-sm font-bold">Size check</p>
            <BadgeTag badge={v.badge as Badge} stamp={turned} />
          </div>
          <dl className="mt-3 grid grid-cols-2 gap-3 text-sm">
            <div className="rounded-lg bg-page p-3"><dt className="text-muted">Size</dt><dd className="font-bold">{sizeLine(v.final_mm as [number, number, number])}</dd></div>
            <div className="rounded-lg bg-page p-3"><dt className="text-muted">Outline vs your photos</dt>
              <dd className={`font-bold ${v.badge === "verified" ? "text-ok-text" : ""}`}>{pctOf(v.outline_match)} <span className="font-normal text-muted">(80% to check)</span></dd></div>
          </dl>
        </Card>
        <Card>
          <p className="text-xs font-bold uppercase tracking-wide text-muted">QA agent</p>
          {turned
            ? <p className="mt-2 text-sm">The outline matches all 4 photos now, so the size is <b>checked</b>. The painting still looks pale next to your front photo: tell me in the chat if it needs fixing.</p>
            : <p className="mt-2 text-sm">The size and shape are fine, but the model faces a different way from your photos: its front is your <b>left</b> photo. Turn it a quarter so the sides line up. No new GPU job is needed.</p>}
          {!turned && (
            <button onClick={onTurn} className="mt-3 inline-flex h-10 items-center gap-2 rounded-lg border border-line px-3 text-sm font-semibold">
              <TurnIcon size={16} />Turn a quarter
            </button>
          )}
        </Card>
      </div>
      <Card className="lg:col-span-2">
        <h3 className="font-bold">Your photos beside the model</h3>
        <p className="mb-3 text-sm text-muted">Left: your photo. Right: the 3D model from the same side. Click one to see it large.</p>
        <PhotoPairs stage={stage} />
      </Card>
    </div>
  );
}

function Bubble({ who, children }: { who: "seller" | "agent"; children: ReactNode }) {
  return (
    <div className={`flex ${who === "seller" ? "justify-end" : "justify-start"}`}>
      <div className={`max-w-[85%] rounded-2xl px-4 py-3 text-[15px] leading-relaxed ${who === "seller" ? "rounded-br-sm bg-brand text-white" : "rounded-bl-sm bg-page"}`}>
        {children}
      </div>
    </div>
  );
}

function Chat() {
  return (
    <div className="grid gap-4 lg:grid-cols-[1fr_1fr]">
      <Card className="p-0 sm:p-0">
        <div className="h-[460px]"><ModelStage src={url(V.turned.glb)} alt="3D model before the fix" names={["Length", "Width", "Height"]} checked /></div>
      </Card>
      <Card className="flex flex-col">
        <div className="flex items-center justify-between">
          <h3 className="font-bold">Fix it with the AI</h3>
          <span className="rounded-md bg-sunken px-2 py-0.5 text-[11.5px] font-semibold">GPT + Codex</span>
        </div>
        <div className="mt-4 space-y-3">
          {demo.chat.map((t, i) => (
            <Bubble key={i} who={t.role === "seller" ? "seller" : "agent"}>
              {t.text}
              {"image" in t && t.image && <img src={url(t.image)} alt="Seller's screenshot" className="mt-2 max-h-40 rounded-lg" />}
            </Bubble>
          ))}
        </div>
      </Card>
    </div>
  );
}

function Compare() {
  const views = useRef<Partial<Record<"a" | "b", ViewerElement>>>({});
  const ready = (side: "a" | "b") => (mv: ViewerElement) => {
    views.current[side] = mv;
    const tagged = mv as unknown as { _synced?: boolean };
    if (tagged._synced) return;
    tagged._synced = true;
    mv.addEventListener("camera-change", e => {
      if ((e as CustomEvent).detail?.source !== "user-interaction") return;
      const other = views.current[side === "a" ? "b" : "a"];
      if (!other) return;
      const o = mv.getCameraOrbit();
      other.cameraOrbit = `${o.theta}rad ${o.phi}rad ${o.radius}m`;
      other.jumpCameraToGoal();
    });
  };
  return (
    <div className="space-y-4">
      <div className="grid gap-4 md:grid-cols-2">
        {([["a", "turned", "Before"], ["b", "fixed", "After"]] as const).map(([k, st, label]) => (
          <Card key={k} className="p-0 sm:p-0">
            <div className="flex items-center justify-between border-b border-line px-4 py-2.5">
              <span className="font-bold">{label}</span><BadgeTag badge={V[st].badge as Badge} small />
            </div>
            <div className="h-[400px]"><ModelStage src={url(V[st].glb)} alt={`${label} model`} still onReady={ready(k)} names={["Length", "Width", "Height"]} /></div>
          </Card>
        ))}
      </div>
      <p className="text-sm text-muted">Turn either model: the other turns with it. Size {sizeLine(V.fixed.final_mm as [number, number, number])} on both.</p>
      <Card>
        <h3 className="font-bold">Your photo, before and after</h3>
        <p className="mb-3 text-sm text-muted">Each side: your photo, the model before, the model after. Click one to see it large.</p>
        <PhotoPairs stage="fixed" compare="turned" />
      </Card>
    </div>
  );
}

function Publish({ live, onLive }: { live: boolean; onLive: () => void }) {
  return (
    <div className="grid gap-4 lg:grid-cols-[1.1fr_1fr]">
      <Card className="p-0 sm:p-0">
        <div className="h-[440px]"><ModelStage src={url(V.fixed.glb)} alt="Final 3D model" names={["Length", "Width", "Height"]} checked rulerOn /></div>
      </Card>
      <Card className="h-fit">
        <div className="flex items-center justify-between"><h3 className="font-bold">Ready to publish</h3><BadgeTag badge="verified" stamp /></div>
        <ul className="mt-3 space-y-2 text-sm">
          {["Real size: " + sizeLine(V.fixed.final_mm as [number, number, number]),
            `Outline matches your photos: ${pctOf(V.fixed.outline_match)}`,
            "Face and colours fixed from your photos",
            "Buyers can turn it and place it in their room"].map(t => (
            <li key={t} className="flex items-start gap-2"><CheckIcon size={16} strokeWidth={3} className="mt-0.5 shrink-0 text-ok-text" />{t}</li>
          ))}
        </ul>
        {live
          ? <>
              <p className="mt-5 rounded-lg bg-ok-soft px-3 py-3 text-sm font-semibold">Live in the shop. Buyers now see the 3D model and the checked size.</p>
              <Link href="/seller" className="mt-3 grid h-11 place-items-center rounded-xl border border-line text-sm font-bold">Back to My products</Link>
            </>
          : <HoldButton onConfirm={onLive} className="mt-5 h-12 w-full rounded-xl bg-brand text-[15px] font-bold text-white">Hold to publish</HoldButton>}
      </Card>
    </div>
  );
}
