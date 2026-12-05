"use client";
import Link from "next/link";
import { useParams, useRouter, useSearchParams } from "next/navigation";
import { useCallback, useEffect, useRef, useState, useSyncExternalStore } from "react";
import { send, useApi, type PhotoCheck, type SellerPhoto, type SellerProduct } from "@/lib/api";
import { isSide, nextMissing, SIDES, VIEW_NAME, VIEWS, type SideState, type View } from "@/lib/sides";
import { BulbIcon, CheckIcon, CloseIcon } from "../icons";
import Orbit from "./Orbit";
import PhotoTips from "./PhotoTips";
import { LoadState } from "./Steps";

/** Capture copilot (S5): camera in the site, one view at a time, with a level guide from the tilt sensor.
 *  The photo is checked by the backend as soon as it is uploaded; the seller may retake or keep it. After a
 *  photo the camera goes on to the next side not taken yet (lib/sides.ts), so the seller never goes back to the
 *  Photos page between sides. Where to stand is shown as a picture (Orbit), not as a sentence. */

/** top and bottom only: where to point (the orbit shows where to stand for the sides) */
const HOW: Partial<Record<View, string>> = { top: "Straight down from above", bottom: "Turned over, straight down" };
const HINT_MS = 3000; // the orbit shows this long when a side starts
const TIPS_SEEN = "truesize.cameraTips"; // the picture tips show before the first camera only
const noSubscribe = () => () => {};
const readTipsSeen = () => { try { return localStorage.getItem(TIPS_SEEN) === "1"; } catch { return true; } };
const LEVEL_OK = 7; // degrees; the backend asks for a retake past 15
const DOWN_OK = 70; // top and bottom: pointing at least this far down

/** How far the camera points below level, from the phone's orientation. Works in portrait and landscape. */
function pitchOf(beta: number, gamma: number) {
  const r = Math.PI / 180;
  const v = Math.max(-1, Math.min(1, Math.cos(beta * r) * Math.cos(gamma * r)));
  return Math.asin(v) / r;
}

type Orientation = { beta: number | null; gamma: number | null };
type PermissionApi = { requestPermission?: () => Promise<"granted" | "denied"> };

function useTilt(enabled: boolean) {
  const [pitch, setPitch] = useState<number | null>(null);
  useEffect(() => {
    if (!enabled) return;
    const on = (e: Orientation) => {
      if (e.beta == null || e.gamma == null) return;
      setPitch(pitchOf(e.beta, e.gamma));
    };
    window.addEventListener("deviceorientation", on as unknown as EventListener);
    return () => window.removeEventListener("deviceorientation", on as unknown as EventListener);
  }, [enabled]);
  return pitch;
}

/** Brightest 5% of a small sample of the live picture. Below 90 the backend calls it too dark. */
function liveP95(video: HTMLVideoElement, canvas: HTMLCanvasElement): number | null {
  if (!video.videoWidth) return null;
  canvas.width = 64; canvas.height = 48;
  const ctx = canvas.getContext("2d", { willReadFrequently: true });
  if (!ctx) return null;
  ctx.drawImage(video, 0, 0, 64, 48);
  const d = ctx.getImageData(0, 0, 64, 48).data;
  const lum: number[] = [];
  for (let i = 0; i < d.length; i += 4) lum.push(0.299 * d[i] + 0.587 * d[i + 1] + 0.114 * d[i + 2]);
  lum.sort((a, b) => a - b);
  return lum[Math.floor(lum.length * 0.95)];
}

function LevelGuide({ view, pitch }: { view: View; pitch: number | null }) {
  if (pitch == null) {
    return <p className="rounded-lg bg-black/60 px-3 py-1 text-xs text-white">No tilt sensor: hold the phone upright and level by eye</p>;
  }
  if (!isSide(view)) {
    const ok = Math.abs(pitch) >= DOWN_OK;
    return (
      <p className={`rounded-lg px-3 py-1 text-sm font-semibold ${ok ? "bg-ok text-white" : "bg-black/60 text-white"}`}>
        {ok ? "Pointing straight down" : `Tip the phone further down (${Math.round(Math.abs(pitch))}°)`}
      </p>
    );
  }
  const ok = Math.abs(pitch) <= LEVEL_OK;
  const deg = Math.round(Math.abs(pitch));
  return (
    <p className={`rounded-lg px-3 py-1 text-sm font-semibold ${ok ? "bg-ok text-white" : "bg-brand text-white"}`}>
      {ok ? "Level" : pitch > 0 ? `Pointing ${deg}° down: lower the phone and level it` : `Pointing ${deg}° up: raise the phone and level it`}
    </p>
  );
}

/** A line that moves with the tilt; it lines up with the fixed centre line when the phone is level. */
function Horizon({ pitch, view }: { pitch: number | null; view: View }) {
  if (pitch == null || !isSide(view)) return null;
  const off = Math.max(-40, Math.min(40, pitch)) * 4; // px
  const ok = Math.abs(pitch) <= LEVEL_OK;
  return (
    <>
      <div className="absolute inset-x-6 top-1/2 h-px bg-surface/70" />
      <div className={`absolute inset-x-10 top-1/2 h-[3px] rounded transition-transform ${ok ? "bg-ok" : "bg-tape"}`}
        style={{ transform: `translateY(${-off}px)` }} />
    </>
  );
}

type Size = { cw: number; ch: number; vw: number; vh: number };

/** A guide, not a rule: where the product's top and bottom were in the reference side photo. Its height is the
 *  same from every side, so matching the lines means a similar distance and an even shape. The worker rescales
 *  each photo, so being off is fine (a big product against a wall cannot always be shot from as far). */
function SizeGuide({ refView, check, size }: { refView: View; check: PhotoCheck; size: Size | null }) {
  if (!check.box || !check.aspect || !size || !size.vw) return null;
  const [, y0, , y1] = check.box;
  const heightOfLong = (y1 - y0) * (check.aspect >= 1 ? 1 / check.aspect : 1); // share of the photo's long side
  const hPx = heightOfLong * Math.max(size.vw, size.vh);
  const cy = ((y0 + y1) / 2) * size.vh;
  const scale = Math.max(size.cw / size.vw, size.ch / size.vh); // the video is shown with object-cover
  const off = (size.vh * scale - size.ch) / 2;
  const top = (cy - hPx / 2) * scale - off, bottom = (cy + hPx / 2) * scale - off;
  if (bottom - top < 24 || top < -4 || bottom > size.ch + 4) return null;
  const line = "absolute inset-x-[14%] border-t-2 border-dashed border-tape";
  return (
    <>
      <div className={line} style={{ top }} />
      <div className={line} style={{ top: bottom }} />
      <p className="absolute left-[14%] -translate-y-full pb-0.5 text-[12.5px] font-semibold text-tape [text-shadow:0_1px_2px_#000]"
        style={{ top }}>Guide: {VIEW_NAME[refView].toLowerCase()} photo size</p>
    </>
  );
}

function stateOf(photo: SellerPhoto | undefined, now: boolean): SideState {
  if (now) return "now";
  if (!photo?.url) return "todo";
  return photo.check && !photo.check.accept ? "retake" : "done";
}

const ROW_TEXT: Record<SideState, string> = {
  done: "text-[#7be0b0]", retake: "text-[#ff8a80]", now: "text-white", todo: "text-white/55",
};
const STATE_NAME: Record<SideState, string> = { done: "done", retake: "retake suggested", now: "now", todo: "not taken" };

/** The sides as a row of words, like a camera's mode row. A short line under the side being taken slides along
 *  as the camera moves on. Green: done. Red: retake suggested. Grey: not taken. Tap a word to take that side.
 *  The row fits a phone; if it ever does not (bottom shown too), it scrolls the side being taken into view. */
function SideRow({ items, onPick, disabled }: {
  items: { v: View; state: SideState }[]; onPick: (v: View) => void; disabled: boolean;
}) {
  const box = useRef<HTMLDivElement>(null);
  const bar = useRef<HTMLSpanElement>(null);
  const now = items.find(i => i.state === "now")?.v ?? null;
  useEffect(() => {
    let live = true;
    const place = () => {
      const row = box.current, line = bar.current;
      const el = now ? row?.querySelector<HTMLElement>(`[data-view="${now}"] span`) : null;
      if (!live || !row || !line) return;
      if (!el) { line.style.opacity = "0"; return; }
      const left = el.offsetLeft; // the word and the line share the row's inner box as their offset parent
      const first = line.style.opacity !== "1";
      line.style.transition = first ? "none" : ""; // slide between sides, but appear in place
      line.style.opacity = "1";
      line.style.width = `${el.offsetWidth}px`;
      line.style.transform = `translateX(${left}px)`;
      if (first) { void line.offsetWidth; line.style.transition = ""; }
      if (row.scrollWidth > row.clientWidth) {
        row.scrollTo({ left: left - (row.clientWidth - el.offsetWidth) / 2, behavior: "smooth" });
      }
    };
    place();
    document.fonts?.ready.then(place);
    return () => { live = false; };
  }, [now, items.length]);
  return (
    <div ref={box} className="no-scrollbar overflow-x-auto" role="group" aria-label="Sides">
      <div className="relative mx-auto flex w-max px-1">
        {items.map(({ v, state }) => (
          <button key={v} type="button" data-view={v} onClick={() => onPick(v)} disabled={disabled}
            aria-current={state === "now" ? "step" : undefined} aria-label={`${VIEW_NAME[v]}: ${STATE_NAME[state]}`}
            className={`h-11 shrink-0 px-2.5 text-[13px] font-bold uppercase tracking-[0.08em] transition-colors ${ROW_TEXT[state]}`}>
            <span className="inline-block">{!isSide(v) && state === "todo" ? `+ ${VIEW_NAME[v]}` : VIEW_NAME[v]}</span>
          </button>
        ))}
        <span ref={bar} aria-hidden="true"
          className="pointer-events-none absolute bottom-1.5 left-0 h-0.5 rounded-full bg-white opacity-0 transition-[transform,width,opacity] duration-300 ease-out" />
      </div>
    </div>
  );
}

export default function CaptureStep() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const { data, error, loading, reload } = useApi<SellerProduct>(`/api/seller/products/${id}`);
  const video = useRef<HTMLVideoElement>(null);
  const probe = useRef<HTMLCanvasElement>(null);
  const stream = useRef<MediaStream | null>(null);
  const visit = useRef(0); // changes when the seller leaves; work that finishes later is dropped
  const [p, setP] = useState<SellerProduct | null>(null);
  const [started, setStarted] = useState(false);
  const [camError, setCamError] = useState<string | null>(null);
  const [picked, setView] = useState<View | null>(null);
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<{ check: PhotoCheck | null; url: string | null } | null>(null);
  const [sendError, setSendError] = useState<string | null>(null);
  const [dark, setDark] = useState(false);
  const [size, setSize] = useState<Size | null>(null);
  const [hint, setHint] = useState(false); // the orbit, for a few seconds when a side starts
  const [help, setHelp] = useState(false); // the bulb: the picture tips and where to stand
  const closeTips = useRef<HTMLButtonElement>(null);
  const bulb = useRef<HTMLButtonElement>(null);
  const helpWas = useRef(false);
  const tipsSeen = useSyncExternalStore(noSubscribe, readTipsSeen, () => true);
  const pitch = useTilt(started);
  const product = p ?? data;
  // ?view=left: start at that view (a side's camera button on the Photos page); the camera then goes on
  const search = useSearchParams();
  // ?colour=3: the photos of one colour variant (its four sides), not the product's own
  const colourId = Number(search.get("colour")) || null;
  const askedRaw = search.get("view");
  const asked = VIEWS.find(v => v === askedRaw && (!colourId || isSide(v))) ?? null; // a colour has only its 4 sides
  const shotsOf = (d: SellerProduct | null) =>
    !d ? [] : colourId ? d.colours.find(c => c.id === colourId)?.photos ?? [] : d.photos;
  const takenOf = (d: SellerProduct | null) => new Set(shotsOf(d).filter(x => x.url).map(x => x.view));
  const back = colourId ? `/seller/${id}/colours/${colourId}` : `/seller/${id}/photos`;
  // until the seller moves on: the asked view, else the first side not taken yet
  const view: View | null = picked ?? asked ?? (data ? nextMissing(takenOf(data), null) ?? "front" : null);
  const hasView = view != null && product != null; // the <video> is on screen only then

  const stop = useCallback(() => { stream.current?.getTracks().forEach(t => t.stop()); stream.current = null; }, []);
  // cacheComponents keeps this page alive but hidden after the seller leaves it (React Activity). Its effects
  // are cleaned up then: switch the camera off and forget this visit, or the page comes back "started" with a
  // stopped camera and shows black.
  useEffect(() => () => {
    visit.current++;
    stop();
    setStarted(false); setResult(null); setView(null); setP(null); setSendError(null); setSize(null); setHint(false); setHelp(false); setBusy(false);
  }, [stop]);

  useEffect(() => {
    if (help) closeTips.current?.focus();
    else if (helpWas.current) bulb.current?.focus();
    helpWas.current = help;
  }, [help]);

  useEffect(() => {
    if (!hint) return;
    const t = setTimeout(() => setHint(false), HINT_MS);
    return () => clearTimeout(t);
  }, [hint, view]);

  useEffect(() => {
    if (!started) return;
    const t = setInterval(() => {
      if (video.current && probe.current) {
        const v = liveP95(video.current, probe.current);
        setDark(v != null && v < 90);
        const el = video.current;
        const n = { cw: el.clientWidth, ch: el.clientHeight, vw: el.videoWidth, vh: el.videoHeight };
        setSize(o => (o && o.cw === n.cw && o.ch === n.ch && o.vw === n.vw && o.vh === n.vh ? o : n));
      }
    }, 500);
    return () => clearInterval(t);
  }, [started]);

  const start = useCallback(async () => {
    setCamError(null);
    // iPhone asks for the tilt sensor on a tap, before anything else waits; Android allows it at once
    const orientation = globalThis.DeviceOrientationEvent as unknown as PermissionApi | undefined;
    if (typeof orientation?.requestPermission === "function") {
      try { await orientation.requestPermission(); } catch { /* the level guide falls back to "level by eye" */ }
    }
    if (!navigator.mediaDevices?.getUserMedia) {
      setCamError("This browser cannot open the camera here. Open the site on your phone through its https address, or upload photos instead.");
      return;
    }
    const at = visit.current;
    try {
      const media = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: { ideal: "environment" }, width: { ideal: 1920 }, height: { ideal: 1440 } }, audio: false,
      });
      if (at !== visit.current) { media.getTracks().forEach(t => t.stop()); return; } // the seller left while it opened
      stream.current?.getTracks().forEach(t => t.stop());
      stream.current = media;
      try { localStorage.setItem(TIPS_SEEN, "1"); } catch { /* storage blocked: the tips show again next time */ }
      setStarted(true); setHint(true);
    } catch (e) {
      const name = (e as Error).name;
      setCamError(name === "NotAllowedError"
        ? "Camera access was blocked. Allow the camera for this site in the browser settings, then try again."
        : "No camera was found. Use your phone, or upload photos instead.");
    }
  }, []);

  // Coming back with camera access already allowed and the tips seen: open it straight away. Not on iPhone,
  // where the tilt sensor needs a tap first.
  useEffect(() => {
    if (started || !tipsSeen) return;
    const needsTap = typeof (globalThis.DeviceOrientationEvent as unknown as PermissionApi | undefined)?.requestPermission === "function";
    if (needsTap || !navigator.permissions?.query) return;
    let live = true;
    navigator.permissions.query({ name: "camera" as PermissionName })
      .then(st => { if (live && st.state === "granted") start(); })
      .catch(() => { /* this browser cannot say; the seller taps Start */ });
    return () => { live = false; };
  }, [started, start, tipsSeen]);

  useEffect(() => {
    if (started && video.current && stream.current) {
      video.current.srcObject = stream.current;
      video.current.play().catch(() => {});
    }
  }, [started, result, help, hasView]);

  const shoot = async () => {
    const v = video.current;
    if (busy || !v || !view || !v.videoWidth) return;
    setBusy(true); setSendError(null); // before any await: a second tap does nothing
    const at = visit.current;
    const tilt = pitch;
    const c = document.createElement("canvas");
    c.width = v.videoWidth; c.height = v.videoHeight;
    c.getContext("2d")?.drawImage(v, 0, 0);
    const blob = await new Promise<Blob | null>(r => c.toBlob(r, "image/jpeg", 0.92));
    c.width = c.height = 0;
    if (!blob) { setBusy(false); return; }
    const body = new FormData();
    body.append("view", view);
    body.append("file", blob, `${view}.jpg`);
    if (tilt != null) body.append("tilt_deg", tilt.toFixed(1));
    if (colourId) body.append("colour", String(colourId));
    try {
      const next = await send<SellerProduct>("POST", `/api/seller/products/${id}/photos`, body);
      if (at !== visit.current) return; // the seller left; the photo is saved, the Photos page shows it
      setP(next);
      const ph = shotsOf(next).find(x => x.view === view);
      setResult({ check: ph?.check ?? null, url: ph?.thumb_url ?? null });
    } catch (e) {
      if (at === visit.current) setSendError((e as Error).message);
    }
    if (at === visit.current) setBusy(false);
  };

  const finish = () => { stop(); router.push(back); };
  const go = (v: View) => { setResult(null); setSendError(null); setHelp(false); setView(v); setHint(true); };
  // after a photo: the next side not taken yet; none left: back to the Photos page
  const upcoming = product && view ? nextMissing(takenOf(product), view) : null;
  const next = () => { if (upcoming) go(upcoming); else finish(); };

  if (!product || !view) return <LoadState loading={loading} error={error} onRetry={reload} />;
  const optional = !isSide(view);
  const shots = shotsOf(product);
  const colour = colourId ? product.colours.find(c => c.id === colourId) ?? null : null;
  // the row: the four sides, then the optional top. Bottom shows only while it is being taken (from the Photos page).
  const rowViews: View[] = colourId ? [...SIDES] : [...SIDES, "top", ...(view === "bottom" ? ["bottom" as const] : [])];
  const items = rowViews.map(v => ({ v, state: stateOf(shots.find(x => x.view === v), v === view && !result) }));
  const orbit = Object.fromEntries(items.map(i => [i.v, i.state])) as Partial<Record<View, SideState>>;
  // the side photo to match in size. A colour: the first colour's photo of this same side, so every colour is
  // shot from the same distance. Otherwise the front, else the first other side where the product was found.
  const same = colour ? product.photos.find(x => x.view === view && x.url && x.check?.box) : undefined;
  const refView: View | null = !isSide(view) ? null
    : same ? view
    : SIDES.find(v => v !== view && shots.find(x => x.view === v && x.url)?.check?.box) ?? null;
  const refCheck = same ? same.check : refView ? shots.find(x => x.view === refView)?.check ?? null : null;
  const levelOk = pitch == null || (isSide(view) ? Math.abs(pitch) <= LEVEL_OK : Math.abs(pitch) >= DOWN_OK);
  const accepted = !result?.check || result.check.accept;

  return (
    <div className="fixed inset-0 z-50 flex flex-col bg-black text-white">
      <header inert={help} className="flex items-center justify-between px-2 pt-2">
        <button onClick={finish} aria-label="Close" className="grid h-11 w-11 place-items-center"><CloseIcon size={22} /></button>
        <h1 className="text-base font-bold">
          {colour ? `${colour.name}: ` : ""}{VIEW_NAME[view]}{optional && <span className="ml-1.5 text-xs font-normal text-white/70">optional</span>}
        </h1>
        <button ref={bulb} onClick={() => setHelp(true)} aria-label="Photo tips" className="grid h-11 w-11 place-items-center"><BulbIcon size={22} /></button>
      </header>
      <div inert={help}><SideRow items={items} onPick={go} disabled={busy} /></div>

      <div className="relative min-h-0 flex-1 overflow-hidden">
        {!started ? (
          <div className="flex h-full flex-col items-center justify-center gap-5 overflow-y-auto px-4 py-4 text-center">
            {tipsSeen
              ? <Orbit states={orbit} size={200} label />
              : <div className="w-full max-w-md text-left"><h2 className="mb-3 text-xl font-extrabold">Good photos</h2><PhotoTips tone="dark" /></div>}
            <button onClick={start} className="h-12 w-full max-w-xs rounded-xl bg-brand px-8 text-base font-bold">Start camera</button>
            {camError && <p role="alert" className="max-w-sm text-sm text-[#ffb4a6]">{camError}</p>}
            {!colourId && <Link href={`/seller/${id}/upload`} className="text-sm text-white/70 underline">Upload photos instead</Link>}
          </div>
        ) : result ? (
          <div className="flex h-full flex-col items-center justify-center gap-4 overflow-y-auto px-4 text-center">
            {result.url && (
              // eslint-disable-next-line @next/next/no-img-element -- the seller's own photo, just uploaded
              <img src={result.url} alt={`${VIEW_NAME[view]} photo`} className="max-h-[42vh] rounded-xl object-contain" />
            )}
            {accepted ? (
              <>
                <p className="flex items-center gap-2 text-lg font-bold text-[#7be0b0]"><CheckIcon size={20} />Good photo</p>
                {result.check?.tip && <p className="max-w-sm rounded-xl bg-surface/10 px-4 py-2 text-left text-sm text-white/85">{result.check.tip}</p>}
              </>
            ) : (
              <div className="max-w-sm rounded-xl bg-white/10 px-4 py-3 text-left">
                <p className="font-bold text-[#ff8a80]">Retake suggested: {result.check!.issues.join(", ")}</p>
                {result.check!.instruction && <p className="mt-1 text-sm">{result.check!.instruction}</p>}
              </div>
            )}
            {upcoming && (
              <div className="flex w-full max-w-sm items-center gap-3 rounded-2xl bg-[#1c1f26] px-3 py-2 text-left">
                <Orbit states={{ ...orbit, [upcoming]: "now" }} size={72} />
                <div><p className="text-xs text-white/70">Next</p><p className="text-base font-bold">{VIEW_NAME[upcoming]} side</p></div>
              </div>
            )}
            <div className="flex w-full max-w-sm gap-3">
              {accepted ? (
                <>
                  <button onClick={() => setResult(null)} className="h-12 w-28 rounded-xl border border-white/40 text-sm font-semibold">Retake</button>
                  <button onClick={next} className="h-12 flex-1 rounded-xl bg-brand px-6 font-bold">
                    {upcoming ? `Next: ${VIEW_NAME[upcoming]}` : "Done"}
                  </button>
                </>
              ) : (
                <>
                  <button onClick={next} className="h-12 w-28 rounded-xl border border-white/40 text-sm font-semibold">Keep it</button>
                  <button onClick={() => setResult(null)} className="h-12 flex-1 rounded-xl bg-brand px-6 font-bold">Retake</button>
                </>
              )}
            </div>
          </div>
        ) : (
          <>
            <video ref={video} playsInline muted className="h-full w-full object-cover" />
            <canvas ref={probe} hidden />
            {/* ghost frame: the whole product inside, its middle on the centre line */}
            <div className="pointer-events-none absolute inset-[9%] rounded-xl border-2 border-dashed border-white/60" />
            <Horizon pitch={pitch} view={view} />
            {refView && refCheck && <SizeGuide refView={refView} check={refCheck} size={size} />}
            <div className="pointer-events-none absolute inset-x-0 top-3 flex flex-col items-center gap-2 px-4">
              <LevelGuide view={view} pitch={pitch} />
              {HOW[view] && <p className="rounded-lg bg-black/60 px-3 py-1 text-sm">{HOW[view]}</p>}
              {dark && <p className="rounded-lg bg-black/60 px-3 py-1 text-xs">Too dark: move to brighter light</p>}
            </div>
            <div aria-hidden={!hint}
              className={`pointer-events-none absolute bottom-3 left-3 rounded-2xl bg-black/60 p-1.5 transition-opacity duration-500 ${hint ? "opacity-100" : "opacity-0"}`}>
              <Orbit states={orbit} size={116} label />
            </div>
          </>
        )}
        {help && (
          <div role="dialog" aria-modal="true" aria-label="Photo tips" onKeyDown={e => { if (e.key === "Escape") setHelp(false); }}
            className="absolute inset-0 z-10 overflow-y-auto bg-[#15171d] px-4 pb-6 pt-3">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-extrabold">Good photos</h2>
              <button ref={closeTips} onClick={() => setHelp(false)} aria-label="Close tips" className="grid h-11 w-11 place-items-center"><CloseIcon size={22} /></button>
            </div>
            <div className="my-2 flex justify-center"><Orbit states={orbit} size={180} label /></div>
            <PhotoTips tone="dark" />
          </div>
        )}
      </div>

      {started && !result && (
        <footer inert={help} className="flex items-center justify-between gap-3 px-6 py-4">
          <span role={sendError ? "alert" : undefined} className={`text-xs ${sendError ? "w-28 text-[#ffb4a6]" : "w-20 text-white/60"}`}>{sendError ?? (pitch != null ? `${Math.round(pitch)}°` : "")}</span>
          <button onClick={shoot} disabled={busy || help} aria-label={`Take the ${VIEW_NAME[view].toLowerCase()} photo`}
            className={`grid h-[72px] w-[72px] place-items-center rounded-full border-4 ${levelOk ? "border-ok" : "border-white"} disabled:opacity-50`}>
            {busy ? <span className="h-7 w-7 animate-spin rounded-full border-[3px] border-white/40 border-t-white" />
              : <span className="h-14 w-14 rounded-full bg-surface" />}
          </button>
          <span className="w-20 text-right">
            {optional && <button onClick={next} className="text-sm font-semibold text-white/80 underline">Skip</button>}
          </span>
        </footer>
      )}
    </div>
  );
}
