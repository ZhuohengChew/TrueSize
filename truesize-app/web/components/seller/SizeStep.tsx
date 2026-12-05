"use client";
import Link from "next/link";
import { useParams, useRouter, useSearchParams } from "next/navigation";
import { useCallback, useEffect, useRef, useState, type KeyboardEvent, type PointerEvent, type RefObject } from "react";
import { send, useApi, type SellerProduct } from "@/lib/api";
import { cm } from "@/lib/format";
import { grown, guidePoints, measureMm, refFor, REFS, type Points, type Pt, type Ref } from "@/lib/sizeCheck";
import { BackIcon, CameraIcon, CardIcon, CheckIcon, CloseIcon, EyeOffIcon, SheetIcon, UploadIcon } from "../icons";
import { LoadState } from "./Steps";

type Shot = { blob: Blob; url: string; w: number; h: number };
type Stage = "camera" | "mark" | "done";

const clamp = (v: number) => Math.min(1, Math.max(0, v));

/** The typed side the width is compared with: the longer floor side, as the backend compares. */
function typedFor(p: SellerProduct): { side: "length" | "width"; mm: number } | null {
  const sides = ([["length", p.length_mm], ["width", p.width_mm]] as const)
    .filter((s): s is readonly ["length" | "width", number] => !!s[1]);
  if (!sides.length) return null;
  const [side, typed] = sides.reduce((a, b) => (b[1] > a[1] ? b : a));
  return { side, mm: typed };
}

function RefSwitch({ value, onChange, dark }: { value: Ref; onChange: (r: Ref) => void; dark?: boolean }) {
  return (
    <div role="group" aria-label="Measure against" className={`flex rounded-full p-1 ${dark ? "bg-white/15" : "bg-sunken"}`}>
      {(["card", "a4"] as const).map(r => {
        const on = r === value, Icon = r === "card" ? CardIcon : SheetIcon;
        return (
          <button key={r} type="button" aria-pressed={on} onClick={() => onChange(r)}
            className={`flex h-9 items-center gap-1.5 rounded-full px-4 text-sm font-bold ${on ? "bg-surface text-ink" : dark ? "text-white" : "text-muted"}`}>
            <Icon size={17} />{REFS[r].name}
          </button>
        );
      })}
    </div>
  );
}

/** A point the seller drags (or moves with the arrow keys), placed as a fraction of the photo box. */
function Handle({ at, label, box, onMove, small }: {
  at: Pt; label: string; box: RefObject<HTMLDivElement | null>; onMove: (p: Pt) => void; small?: boolean;
}) {
  const move = (e: PointerEvent<HTMLButtonElement>) => {
    if (!e.currentTarget.hasPointerCapture(e.pointerId) || !box.current) return;
    const r = box.current.getBoundingClientRect();
    onMove([clamp((e.clientX - r.left) / r.width), clamp((e.clientY - r.top) / r.height)]);
  };
  const key = (e: KeyboardEvent<HTMLButtonElement>) => {
    const d: Record<string, Pt> = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] };
    if (!d[e.key]) return;
    e.preventDefault();
    const step = e.shiftKey ? 0.01 : 0.002;
    onMove([clamp(at[0] + d[e.key][0] * step), clamp(at[1] + d[e.key][1] * step)]);
  };
  return (
    <button type="button" aria-label={label} onKeyDown={key} onPointerMove={move}
      onPointerDown={e => e.currentTarget.setPointerCapture(e.pointerId)}
      className="absolute grid h-11 w-11 -translate-x-1/2 -translate-y-1/2 touch-none place-items-center"
      style={{ left: `${at[0] * 100}%`, top: `${at[1] * 100}%` }}>
      <span className={`rounded-full bg-white shadow-[0_2px_6px_rgba(0,0,0,0.45)] ${small ? "h-4 w-4 ring-[3px] ring-ink" : "h-[18px] w-[18px] ring-2 ring-ink"}`} />
    </button>
  );
}

/** The optional size photo: a card or A4 sheet flat on the floor against the product's front measures its width.
 *  Camera (or a file), then the seller checks the outline and the width's ends, then the backend saves the blurred
 *  photo and compares the width with the typed size (api/app/size_check.py). */
export default function SizeStep() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const fromFile = useSearchParams().get("from") === "file";
  const { data, error, loading, reload } = useApi<SellerProduct>(`/api/seller/products/${id}`);
  const video = useRef<HTMLVideoElement>(null);
  const stream = useRef<MediaStream | null>(null);
  const file = useRef<HTMLInputElement>(null);
  const box = useRef<HTMLDivElement>(null);
  const [picked, setRef] = useState<Ref | null>(null);
  const [stage, setStage] = useState<Stage>("camera");
  const [started, setStarted] = useState(false);
  const [camError, setCamError] = useState<string | null>(null);
  const [frame, setFrame] = useState<{ w: number; h: number } | null>(null);
  const [shot, setShot] = useState<Shot | null>(null);
  const [pts, setPts] = useState<Points | null>(null);
  const [saved, setSaved] = useState<SellerProduct | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const back = `/seller/${id}/photos`;

  const stop = useCallback(() => { stream.current?.getTracks().forEach(t => t.stop()); stream.current = null; setStarted(false); }, []);
  // the page stays alive but hidden after the seller leaves (cacheComponents): switch the camera off and forget
  // this visit, so the next one starts fresh
  useEffect(() => () => {
    stop();
    setStage("camera"); setShot(null); setPts(null); setSaved(null); setErr(null); setRef(null);
  }, [stop]);
  useEffect(() => () => { if (shot) URL.revokeObjectURL(shot.url); }, [shot]);
  useEffect(() => {
    if (started && video.current && stream.current) {
      video.current.srcObject = stream.current;
      video.current.play().catch(() => {});
    }
  }, [started, stage]);

  const start = useCallback(async () => {
    setCamError(null);
    if (!navigator.mediaDevices?.getUserMedia) {
      setCamError("This browser cannot open the camera here. Use the site's https address on your phone, or upload a photo.");
      return;
    }
    try {
      stream.current = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: { ideal: "environment" }, width: { ideal: 1920 }, height: { ideal: 1440 } }, audio: false,
      });
      setStarted(true);
    } catch (e) {
      setCamError((e as Error).name === "NotAllowedError"
        ? "Camera access was blocked. Allow the camera for this site in the browser settings, or upload a photo."
        : "No camera was found. Upload a photo instead.");
    }
  }, []);

  if (!data) return <LoadState loading={loading} error={error} onRetry={reload} />;
  const p = saved ?? data;
  const ref: Ref = picked ?? p.size_check?.ref ?? refFor(p.length_mm, p.width_mm);

  const toMark = (s: Shot) => { setShot(s); setPts(guidePoints(ref)); setErr(null); setStage("mark"); };
  const shoot = async () => {
    const v = video.current;
    if (!v?.videoWidth) return;
    const c = document.createElement("canvas");
    c.width = v.videoWidth; c.height = v.videoHeight;
    c.getContext("2d")?.drawImage(v, 0, 0);
    const blob = await new Promise<Blob | null>(r => c.toBlob(r, "image/jpeg", 0.92));
    if (!blob) return;
    stop();
    toMark({ blob, url: URL.createObjectURL(blob), w: c.width, h: c.height });
  };
  const pickFile = (f: File | undefined) => {
    if (!f) return;
    if (!f.type.startsWith("image/")) { setCamError("Choose a photo (JPG, PNG or WebP)."); return; }
    const url = URL.createObjectURL(f);
    const im = new Image();
    im.onload = () => { stop(); toMark({ blob: f, url, w: im.naturalWidth, h: im.naturalHeight }); };
    im.onerror = () => { URL.revokeObjectURL(url); setCamError("This photo could not be opened. Use JPG, PNG or WebP."); };
    im.src = url;
    if (file.current) file.current.value = "";
  };
  const retake = () => { setShot(null); setPts(null); setErr(null); setStage("camera"); };
  const use = async () => {
    if (!shot || !pts) return;
    setBusy(true); setErr(null);
    const body = new FormData();
    body.append("ref", ref);
    body.append("points", JSON.stringify(pts));
    body.append("file", shot.blob, "size.jpg");
    try {
      setSaved(await send<SellerProduct>("POST", `/api/seller/products/${id}/size-check`, body));
      setStage("done");
    } catch (e) { setErr((e as Error).message); }
    setBusy(false);
  };
  const takeMeasured = async () => {
    const c = p.size_check;
    if (!c?.side) return;
    setBusy(true); setErr(null);
    try {
      await send("PATCH", `/api/seller/products/${id}`, { [`${c.side}_mm`]: Math.round(c.measured_mm * 10) / 10 });
      router.push(back);
    } catch (e) { setErr((e as Error).message); setBusy(false); }
  };

  const fileInput = <input ref={file} type="file" accept="image/*" hidden aria-label="Size photo" onChange={e => pickFile(e.target.files?.[0])} />;

  if (stage === "camera") {
    const g = guidePoints(ref);
    return (
      <div className="fixed inset-0 z-50 flex flex-col bg-black text-white">
        <header className="flex items-center justify-between gap-2 px-3 py-3">
          <Link href={back} aria-label="Close" onClick={stop} className="grid h-11 w-11 place-items-center"><CloseIcon size={22} /></Link>
          <RefSwitch value={ref} onChange={setRef} dark />
          <span className="w-11" />
        </header>
        <div className="relative min-h-0 flex-1 overflow-hidden">
          {started ? (
            <>
              <video ref={video} playsInline muted className="h-full w-full object-cover"
                onLoadedMetadata={e => setFrame({ w: e.currentTarget.videoWidth, h: e.currentTarget.videoHeight })} />
              {/* the guide in the photo's own pixels; "slice" crops the way object-cover does, so it lines up with
                  the photo the shutter takes, and the marking starts on it */}
              {frame && (
                <svg className="pointer-events-none absolute inset-0 h-full w-full" viewBox={`0 0 ${frame.w} ${frame.h}`}
                  preserveAspectRatio="xMidYMid slice" aria-hidden="true">
                  <polygon points={g.corners.map(q => `${q[0] * frame.w},${q[1] * frame.h}`).join(" ")} fill="none" stroke="#fff"
                    strokeWidth="2.5" strokeDasharray="7 6" strokeLinejoin="round" vectorEffect="non-scaling-stroke" />
                  <line x1={g.corners[0][0] * frame.w} y1={g.corners[0][1] * frame.h} x2={g.corners[1][0] * frame.w} y2={g.corners[1][1] * frame.h}
                    stroke="var(--color-tape)" strokeWidth="5" strokeLinecap="round" vectorEffect="non-scaling-stroke" />
                </svg>
              )}
              <p className="pointer-events-none absolute inset-x-0 bottom-4 flex justify-center">
                <span className="flex items-center gap-2 rounded-full bg-black/70 px-3 py-1.5 text-[13px] font-bold">
                  <span className="h-1 w-[18px] rounded bg-tape" />{REFS[ref].label}
                </span>
              </p>
            </>
          ) : (
            <div className="flex h-full flex-col items-center justify-center gap-5 px-6 text-center">
              <svg width="220" height="150" viewBox="60 240 270 240" aria-hidden="true">
                <polygon points="96,252 294,252 320,292 70,292" fill="#8f9db3" />
                <rect x="70" y="292" width="250" height="108" rx="6" fill="#6f7f96" />
                <polygon points={ref === "card" ? "150,414 240,414 252,458 137,458" : "112,414 278,414 300,470 90,470"}
                  fill="none" stroke="#fff" strokeWidth="2.5" strokeDasharray="7 6" strokeLinejoin="round" />
                <line x1={ref === "card" ? 150 : 112} y1="414" x2={ref === "card" ? 240 : 278} y2="414" stroke="var(--color-tape)" strokeWidth="5" />
              </svg>
              <p className="text-sm font-bold text-white/85">{REFS[ref].label}</p>
              <div className="flex flex-wrap justify-center gap-3">
                {!fromFile && (
                  <button onClick={start} className="flex h-12 items-center gap-2 rounded-xl bg-brand px-6 font-bold"><CameraIcon size={19} />Camera</button>
                )}
                <button onClick={() => file.current?.click()}
                  className={`flex h-12 items-center gap-2 rounded-xl px-6 font-bold ${fromFile ? "bg-brand" : "border border-white/40"}`}>
                  <UploadIcon size={19} />Upload a file
                </button>
              </div>
              {camError && <p role="alert" className="max-w-sm text-sm text-[#ffb4a6]">{camError}</p>}
            </div>
          )}
        </div>
        {started && (
          <footer className="flex items-center justify-center py-5">
            <button onClick={shoot} aria-label="Take the size photo" className="grid h-[76px] w-[76px] place-items-center rounded-full border-4 border-white">
              <span className="h-[58px] w-[58px] rounded-full bg-surface" />
            </button>
          </footer>
        )}
        {fileInput}
      </div>
    );
  }

  if (stage === "mark" && shot && pts) {
    const aspect = shot.w / shot.h;
    const mm = measureMm(ref, pts, aspect);
    const typed = typedFor(p);
    const blurPts = grown(pts.corners).map(q => `${q[0] * shot.w},${q[1] * shot.h}`).join(" ");
    const set = (key: "corners" | "ends", i: number) => (q: Pt) =>
      setPts(o => (o ? { ...o, [key]: o[key].map((x, j) => (j === i ? q : x)) } : o));
    const mid: Pt = [(pts.ends[0][0] + pts.ends[1][0]) / 2, (pts.ends[0][1] + pts.ends[1][1]) / 2];
    const names = ["far left", "far right", "near right", "near left"];
    return (
      <div className="fixed inset-0 z-50 flex flex-col bg-[#15171d]">
        <header className="flex items-center justify-between gap-2 px-3 py-2.5 text-white">
          <button onClick={retake} aria-label="Retake" className="grid h-11 w-11 place-items-center"><BackIcon size={22} /></button>
          <RefSwitch value={ref} onChange={setRef} dark />
          <span className="w-11" />
        </header>
        <div className="flex min-h-0 flex-1 items-center justify-center overflow-hidden px-2">
          <div ref={box} className="relative select-none"
            style={{ aspectRatio: `${shot.w} / ${shot.h}`, width: `min(100%, calc((100dvh - 360px) * ${aspect}))` }}>
            <svg className="absolute inset-0 h-full w-full" viewBox={`0 0 ${shot.w} ${shot.h}`} preserveAspectRatio="none" aria-hidden="true">
              <defs>
                <clipPath id="size-ref"><polygon points={blurPts} /></clipPath>
                <filter id="size-blur" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation={shot.w / 90} /></filter>
              </defs>
              <image href={shot.url} width={shot.w} height={shot.h} />
              <image href={shot.url} width={shot.w} height={shot.h} clipPath="url(#size-ref)" filter="url(#size-blur)" />
              <polygon points={pts.corners.map(q => `${q[0] * shot.w},${q[1] * shot.h}`).join(" ")} fill="none" stroke="#fff"
                strokeWidth="2" vectorEffect="non-scaling-stroke" strokeLinejoin="round" />
              <line x1={pts.ends[0][0] * shot.w} y1={pts.ends[0][1] * shot.h} x2={pts.ends[1][0] * shot.w} y2={pts.ends[1][1] * shot.h}
                stroke="var(--color-tape)" strokeWidth="8" vectorEffect="non-scaling-stroke" />
              <line x1={pts.ends[0][0] * shot.w} y1={pts.ends[0][1] * shot.h} x2={pts.ends[1][0] * shot.w} y2={pts.ends[1][1] * shot.h}
                stroke="var(--color-ink)" strokeWidth="4" strokeDasharray="1.2 9" vectorEffect="non-scaling-stroke" />
            </svg>
            {mm != null && (
              <span className="dim-label dim-tape absolute -translate-x-1/2 -translate-y-[150%]" style={{ left: `${mid[0] * 100}%`, top: `${mid[1] * 100}%` }}>{cm(mm)}</span>
            )}
            {pts.ends.map((q, i) => (
              <Handle key={`e${i}`} at={q} box={box} small onMove={set("ends", i)} label={`Move the ${i ? "right" : "left"} end of the width`} />
            ))}
            {pts.corners.map((q, i) => (
              <Handle key={`c${i}`} at={q} box={box} onMove={set("corners", i)} label={`Move the ${REFS[ref].name.toLowerCase()}'s ${names[i]} corner`} />
            ))}
          </div>
        </div>
        <section className="rounded-t-[20px] bg-surface px-4 pb-7 pt-5">
          <div className="flex items-center justify-between gap-2">
            <h1 className="text-[19px] font-extrabold">{ref === "card" ? "Card" : "A4 sheet"}</h1>
            <span className="flex items-center gap-1.5 rounded-full bg-sunken px-2.5 py-1.5 text-[13px] font-bold"><EyeOffIcon size={16} />Blurred</span>
          </div>
          <div className="mt-3 grid grid-cols-2 gap-3">
            <div className="rounded-2xl bg-page px-3.5 py-3">
              <p className="text-[13px] text-muted">Measured width</p>
              <p className="num mt-0.5 text-[26px] font-extrabold">{mm != null ? cm(mm) : "–"}</p>
            </div>
            <div className="rounded-2xl bg-page px-3.5 py-3">
              <p className="text-[13px] text-muted">Typed {typed?.side ?? "size"}</p>
              <p className="num mt-0.5 text-[26px] font-extrabold text-muted">{typed ? cm(typed.mm) : "–"}</p>
            </div>
          </div>
          {err && <p role="alert" className="mt-3 text-sm text-bad">{err}</p>}
          <div className="mt-4 flex gap-2.5">
            <button onClick={retake} className="h-[50px] flex-1 rounded-xl border border-line text-[15px] font-bold">Retake</button>
            <button onClick={use} disabled={busy || mm == null}
              className="h-[50px] flex-[2] rounded-xl bg-brand text-[15px] font-bold text-white hover:bg-brand-dark disabled:opacity-45">
              {busy ? "Saving…" : "Use"}
            </button>
          </div>
        </section>
      </div>
    );
  }

  // done: the backend measured the blurred photo again and compared it with the typed size
  const c = p.size_check;
  if (!c) return <LoadState loading={false} error={new Error("The size photo was not saved. Take it again.")} onRetry={retake} />;
  return (
    <div className="mx-auto flex min-h-[70vh] max-w-md flex-col justify-center gap-4 px-4 py-8">
      {/* eslint-disable-next-line @next/next/no-img-element -- the seller's own photo, blurred by the backend */}
      <img src={c.thumb_url} alt="Size photo, card blurred" className="mx-auto max-h-56 rounded-2xl object-contain" />
      {c.match === true && <p className="flex items-center justify-center gap-2 text-xl font-extrabold text-ok-text"><CheckIcon size={22} strokeWidth={2.8} />Width matches</p>}
      {c.match === false && <p className="text-center text-xl font-extrabold">Sizes differ</p>}
      {c.match == null && <p className="text-center text-xl font-extrabold">Width measured</p>}
      <div className="grid grid-cols-2 gap-3">
        <div className={`rounded-2xl px-3.5 py-3 ${c.match === false ? "bg-brand-soft" : "bg-surface ring-1 ring-inset ring-card-line"}`}>
          <p className={`text-[13px] ${c.match === false ? "text-brand-dark" : "text-muted"}`}>Measured width</p>
          <p className="num mt-0.5 text-[26px] font-extrabold">{cm(c.measured_mm)}</p>
        </div>
        <div className="rounded-2xl bg-surface px-3.5 py-3 ring-1 ring-inset ring-card-line">
          <p className="text-[13px] text-muted">Typed {c.side ?? "size"}</p>
          <p className="num mt-0.5 text-[26px] font-extrabold">{c.typed_mm ? cm(c.typed_mm) : "–"}</p>
        </div>
      </div>
      {c.match === false && c.typed_mm && <p className="text-center text-[13px] text-muted">Kept at {cm(c.typed_mm)}: no &quot;Checked&quot; badge</p>}
      {err && <p role="alert" className="text-center text-sm text-bad">{err}</p>}
      {c.match === false ? (
        <div className="flex flex-col gap-2.5">
          <button onClick={takeMeasured} disabled={busy} className="h-[50px] rounded-xl bg-brand text-[15px] font-bold text-white hover:bg-brand-dark disabled:opacity-45">
            Use {cm(c.measured_mm)}
          </button>
          <div className="flex gap-2.5">
            <Link href={back} className="grid h-[46px] flex-1 place-items-center rounded-xl border border-line text-[15px] font-bold">Keep {c.typed_mm ? cm(c.typed_mm) : ""}</Link>
            <button onClick={retake} className="h-[46px] flex-1 rounded-xl border border-line text-[15px] font-bold">Retake</button>
          </div>
        </div>
      ) : (
        <Link href={back} className="grid h-[50px] place-items-center rounded-xl bg-brand text-[15px] font-bold text-white hover:bg-brand-dark">Done</Link>
      )}
    </div>
  );
}
