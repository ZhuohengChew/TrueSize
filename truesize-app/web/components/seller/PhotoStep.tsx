"use client";
import { SHOWCASE } from "@/lib/showcase-mode";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { useDemoMode, warmDemo } from "@/lib/demo";
import { attachDemoPhotos, isDemoRun } from "@/lib/demo-api";
import { getJson, send, useApi, type PhotoCheck, type SellerPhoto, type SellerProduct } from "@/lib/api";
import Link from "next/link";
import { cm, sizeLine } from "@/lib/format";
import { useDevice } from "@/lib/scanApp";
import { VIEW_NAME, type View } from "@/lib/sides";
import { CameraIcon, CardIcon, CheckIcon, ScanIcon, SheetIcon, TrashIcon, UploadIcon } from "../icons";
import Orbit from "./Orbit";
import PhotoTips from "./PhotoTips";
import ScanSheet from "./ScanSheet";
import { LoadState, Notice, SellerShell } from "./Steps";

/** Upload one view's photo; the backend checks it and returns the product. colour: a colour variant's id. */
export async function uploadPhoto(productId: number, view: string, f: File, colour?: number) {
  const body = new FormData();
  body.append("view", view); body.append("file", f);
  if (colour) body.append("colour", String(colour));
  return send<SellerProduct>("POST", `/api/seller/products/${productId}/photos`, body);
}

/** One view photo: take it with the camera, upload or drop a file, see its check. colour: a colour variant's id,
 *  for that colour's photos (the colour page); left out for the product's own photos. */
export function Slot({ product, view, required, url, check, onChange, colour }: {
  product: SellerProduct; view: string; required: boolean; url: string | null; check: PhotoCheck | null;
  onChange: (p: SellerProduct) => void; colour?: number;
}) {
  const file = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [over, setOver] = useState(false);
  const name = VIEW_NAME[view as View];
  const camera = `/seller/${product.id}/capture?view=${view}${colour ? `&colour=${colour}` : ""}`;

  const upload = async (f: File | undefined) => {
    if (!f) return;
    if (!f.type.startsWith("image/")) { setError("Choose a photo (JPG, PNG or WebP)."); return; }
    setBusy(true); setError(null);
    try { onChange(await uploadPhoto(product.id, view, f, colour)); }
    catch (e) { setError((e as Error).message); }
    setBusy(false);
    if (file.current) file.current.value = "";
  };
  const remove = async () => {
    setBusy(true); setError(null);
    try { onChange(await send<SellerProduct>("DELETE", `/api/seller/products/${product.id}/photos/${view}${colour ? `?colour=${colour}` : ""}`)); }
    catch (e) { setError((e as Error).message); }
    setBusy(false);
  };

  return (
    <div className="flex flex-col">
      <div
        onDragOver={e => { e.preventDefault(); setOver(true); }} onDragLeave={() => setOver(false)}
        onDrop={e => { e.preventDefault(); setOver(false); upload(e.dataTransfer.files[0]); }}
        className={`relative aspect-square overflow-hidden rounded-lg border-2 bg-page ${over ? "border-ink" : url ? "border-line" : "border-dashed border-line"}`}
      >
        {url
          // eslint-disable-next-line @next/next/no-img-element
          ? <img src={url} alt={`${name} photo`} className="h-full w-full object-cover" />
          : (
            <div className="flex h-full w-full flex-col items-center justify-center gap-2 px-2 text-center text-muted">
              <Orbit states={{ [view]: "now" }} tone="light" size={64} />
              <Link href={camera} className="rounded-xl bg-brand px-3 py-1.5 text-xs font-bold text-white hover:bg-brand-dark">Take with camera</Link>
              <button type="button" onClick={() => file.current?.click()} disabled={busy}
                className="text-xs font-semibold underline hover:text-ink">Upload a file</button>
              <span className="hidden text-[12.5px] sm:block">or drop a file here</span>
            </div>
          )}
        {url && (check && !check.accept
          ? <span className="absolute left-2 top-2 grid h-6 w-6 place-items-center rounded-full bg-brand text-xs font-bold text-white" aria-label="Retake suggested">!</span>
          : <span className="absolute left-2 top-2 grid h-6 w-6 place-items-center rounded-full bg-ok text-white"><CheckIcon size={14} /></span>)}
        {url && !busy && (
          <button type="button" onClick={remove} aria-label={`Remove ${name} photo`}
            className="absolute right-1.5 top-1.5 grid h-8 w-8 place-items-center rounded-full bg-surface/90 text-muted shadow hover:text-ink"><TrashIcon size={15} /></button>
        )}
        {busy && <div className="absolute inset-0 grid place-items-center bg-surface/75"><span className="h-8 w-8 animate-spin rounded-full border-[3px] border-line border-t-brand" /></div>}
        <input ref={file} type="file" accept="image/*" hidden onChange={e => upload(e.target.files?.[0])} aria-label={`${name} photo`} />
      </div>
      <div className="mt-2 flex flex-col gap-1.5">
        <div className="min-w-0">
          <p className="text-sm font-bold">{name}{!required && <span className="ml-1.5 rounded-lg bg-page px-1.5 py-0.5 text-xs font-semibold text-muted">Optional</span>}</p>
        </div>
        {url && !busy && (
          <div className="flex flex-wrap gap-1">
            <Link href={camera} className="rounded-lg border border-line px-2 py-1 text-xs font-semibold hover:border-ink">Retake</Link>
            <button type="button" onClick={() => file.current?.click()} className="rounded-lg border border-line px-2 py-1 text-xs font-semibold hover:border-ink">Upload</button>
          </div>
        )}
      </div>
      {url && check && !check.accept && (
        <p className="mt-1 rounded-lg border border-line bg-sunken px-2 py-1 text-xs">
          <b>Retake suggested: {check.issues.join(", ")}.</b> {check.instruction}
        </p>
      )}
      {/* an uploaded file carries no phone tilt, so a side photo taken from above passes every other check;
          from above, the generator makes the model too tall (docs/04 finding) */}
      {url && check && check.accept && required && typeof check.tilt_deg !== "number" && (
        <p className="mt-1 text-xs text-muted">
          Angle not checked. If you took it from above,{" "}
          <Link href={camera} className="font-bold text-price">retake it with the camera</Link>.
        </p>
      )}
      {error &&<p className="mt-1 text-xs text-bad" role="alert">{error}</p>}
    </div>
  );
}

/** What is taken so far, read only: each side's photo or an empty outline, its name coloured like the camera's
 *  side row (green done, red retake suggested, grey not taken). Taking and replacing photos happens behind the
 *  Camera and Upload tiles, so this page has no button per side. */
function YourPhotos({ sides, extra }: { sides: SellerPhoto[]; extra: SellerPhoto[] }) {
  const flagged = [...sides, ...extra].filter(x => x.url && x.check && !x.check.accept);
  const added = extra.filter(x => x.url).map(x => VIEW_NAME[x.view as View]);
  return (
    <section aria-label="Your photos" className="rounded-2xl bg-surface p-4 ring-1 ring-inset ring-card-line">
      <h2 className="mb-3 text-[17px] font-bold">Your photos</h2>
      <ul className="grid grid-cols-4 gap-2">
        {sides.map(x => {
          const bad = !!x.url && !!x.check && !x.check.accept;
          const name = VIEW_NAME[x.view as View];
          return (
            <li key={x.view} className="flex flex-col items-center gap-1.5">
              {x.thumb_url
                // eslint-disable-next-line @next/next/no-img-element -- the seller's own photo
                ? <img src={x.thumb_url} alt={`${name} photo`} className="aspect-square w-full rounded-xl object-cover" />
                : <span className="grid aspect-square w-full place-items-center rounded-xl border-2 border-dashed border-line" aria-hidden="true">
                    <Orbit states={{ [x.view as View]: "now" }} tone="light" size={52} />
                  </span>}
              <span className={`text-[13px] font-bold ${bad ? "text-bad" : x.url ? "text-ok-text" : "text-muted"}`}>
                {name}<span className="sr-only">{bad ? ": retake suggested" : x.url ? ": done" : ": not taken"}</span>
              </span>
            </li>
          );
        })}
      </ul>
      {flagged.length > 0 && (
        <p className="mt-3 text-sm text-bad">
          Retake suggested: {flagged.map(x => `${VIEW_NAME[x.view as View]} (${x.check!.issues.join(", ")})`).join(", ")}
        </p>
      )}
      {added.length > 0 && <p className="mt-2 text-sm text-muted">Also added: {added.join(", ")}</p>}
    </section>
  );
}

/** The model is the seller's 3D scan: what it measured against the typed size, in place of the photo strip. */
function YourScan({ p }: { p: SellerProduct }) {
  const c = p.scan!;
  return (
    <section aria-label="Your 3D scan" className="rounded-2xl bg-surface p-4 ring-1 ring-inset ring-card-line">
      <h2 className="mb-3 text-[17px] font-bold">Your 3D scan</h2>
      <div className="flex gap-3">
        <div className="grid aspect-square w-28 shrink-0 place-items-center overflow-hidden rounded-xl bg-page text-ink sm:w-36">
          {p.cover_url
            // eslint-disable-next-line @next/next/no-img-element -- the listing's cover, made from the scan when there are no photos
            ? <img src={p.cover_url} alt="" className="h-full w-full object-cover" />
            : <ScanIcon size={40} />}
        </div>
        <div className="min-w-0">
          {c.match === true && <p className="flex items-center gap-1.5 text-[15px] font-bold text-ok-text"><CheckIcon size={16} strokeWidth={2.8} />Matches your size</p>}
          {c.match === false && <p className="text-[15px] font-bold text-bad">Sizes differ</p>}
          {c.match == null && <p className="text-[15px] font-bold">Measured</p>}
          <dl className="mt-1.5 grid grid-cols-[auto_auto] justify-start gap-x-3 gap-y-0.5 text-[13px]">
            <dt className="text-muted">Scan</dt><dd className="num font-semibold">{sizeLine(c.scan_mm)}</dd>
            {c.typed_mm && <><dt className="text-muted">Typed</dt><dd className="num font-semibold">{sizeLine(c.typed_mm)}</dd></>}
          </dl>
        </div>
      </div>
    </section>
  );
}

/** The optional size photo (SizeStep): a card or A4 sheet on the floor measured the width. Status words only. */
function SizeSlot({ product, onChange }: { product: SellerProduct; onChange: (p: SellerProduct) => void }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const c = product.size_check;
  const page = `/seller/${product.id}/size`;
  const remove = async () => {
    setBusy(true); setError(null);
    try { onChange(await send<SellerProduct>("DELETE", `/api/seller/products/${product.id}/photos/size`)); }
    catch (e) { setError((e as Error).message); }
    setBusy(false);
  };
  return (
    <section className="rounded-2xl bg-surface p-4 ring-1 ring-inset ring-card-line">
      <h2 className="flex items-center gap-2 text-[17px] font-bold">
        Size check <span className="rounded-lg bg-page px-1.5 py-0.5 text-xs font-semibold text-muted">Optional</span>
      </h2>
      <div className="mt-3 flex gap-3">
        <div className={`relative aspect-square w-32 shrink-0 overflow-hidden rounded-xl sm:w-40 ${c ? "" : "flex items-center justify-center gap-2.5 border-2 border-dashed border-line bg-page text-ink"}`}>
          {c ? (
            <>
              {/* eslint-disable-next-line @next/next/no-img-element -- the seller's own photo, card blurred by the backend */}
              <img src={c.thumb_url} alt="Size photo, card blurred" className="h-full w-full object-cover" />
              <span className={`absolute left-2 top-2 grid h-6 w-6 place-items-center rounded-full text-white ${c.match === false ? "bg-brand text-xs font-bold" : "bg-ok"}`}
                aria-label={c.match === false ? "Sizes differ" : "Measured"}>
                {c.match === false ? "!" : <CheckIcon size={14} />}
              </span>
            </>
          ) : <><CardIcon size={34} /><SheetIcon size={30} /></>}
          {busy && <div className="absolute inset-0 grid place-items-center bg-surface/75"><span className="h-8 w-8 animate-spin rounded-full border-[3px] border-line border-t-brand" /></div>}
        </div>
        <div className="flex min-w-0 flex-1 flex-col justify-between gap-2">
          {c ? (
            <div>
              {c.match === true && <p className="flex items-center gap-1.5 text-[15px] font-bold text-ok-text"><CheckIcon size={16} strokeWidth={2.8} />Width matches</p>}
              {c.match === false && <p className="text-[15px] font-bold text-brand-dark">Sizes differ</p>}
              {c.match == null && <p className="text-[15px] font-bold">Width measured</p>}
              <dl className="mt-1.5 grid grid-cols-[auto_auto] justify-start gap-x-3 gap-y-0.5 text-[13px]">
                <dt className="text-muted">Measured</dt><dd className="num font-semibold">{cm(c.measured_mm)}</dd>
                {c.typed_mm && <><dt className="text-muted">Typed</dt><dd className="num font-semibold">{cm(c.typed_mm)}</dd></>}
                <dt className="text-muted">With</dt><dd className="font-semibold">{c.ref === "card" ? "Card" : "A4 sheet"}</dd>
              </dl>
            </div>
          ) : (
            <div>
              <p className="text-sm font-bold">Card or A4 sheet</p>
              <p className="text-[13px] text-muted">Not measured yet</p>
            </div>
          )}
          <div className="flex flex-wrap items-center gap-2">
            <Link href={page} className="flex h-10 items-center gap-1.5 rounded-xl bg-brand px-3.5 text-sm font-bold text-white hover:bg-brand-dark">
              <CameraIcon size={17} />{c ? "Retake" : "Camera"}
            </Link>
            {c ? (
              <button type="button" onClick={remove} disabled={busy} aria-label="Remove size photo"
                className="grid h-10 w-10 place-items-center rounded-xl border border-line text-muted hover:text-ink"><TrashIcon size={16} /></button>
            ) : (
              <Link href={`${page}?from=file`} className="text-[13px] font-semibold underline hover:text-ink">Upload a file</Link>
            )}
          </div>
          {error && <p role="alert" className="text-xs text-bad">{error}</p>}
        </div>
      </div>
    </section>
  );
}

export default function PhotoStep() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const [demoOn] = useDemoMode();
  useEffect(() => { if (demoOn) warmDemo(); }, [demoOn]);
  const { data, error, loading, reload } = useApi<SellerProduct>(`/api/seller/products/${id}`);
  const [fresh, setFresh] = useState<SellerProduct | null>(null);
  const [starting, setStarting] = useState(false);
  const [failure, setFailure] = useState<string | null>(null);
  const [scanSheet, setScanSheet] = useState(false);
  const device = useDevice();
  // the page stays alive while hidden (cacheComponents); drop the last upload's copy when the seller leaves,
  // so photos taken on the camera page show when they come back (useApi fetches again)
  useEffect(() => () => { setFresh(null); setStarting(false); setFailure(null); setScanSheet(false); }, []);
  // back from the TrueSize Scan app (or another tab): show the scan it sent
  useEffect(() => {
    const back = () => {
      if (document.visibilityState === "visible") getJson<SellerProduct>(`/api/seller/products/${id}`).then(setFresh, () => {});
    };
    document.addEventListener("visibilitychange", back);
    return () => document.removeEventListener("visibilitychange", back);
  }, [id]);
  const p = fresh ?? data;
  if (!p) return <LoadState loading={loading} error={error} onRetry={reload} />;

  const generating = !!p.job?.active;
  const start = async () => {
    // demo mode: the recorded run takes over from the 3D build, so nothing waits on the GPU
    setStarting(true); setFailure(null);
    try {
      await send("POST", `/api/seller/products/${p.id}/${p.model ? "regenerate" : "generate"}`);
      // demo mode: the recorded run is ready at once, so straight on to the review
      router.push(demoOn ? `/seller/${p.id}/review` : `/seller/${p.id}/generate`);
    } catch (e) { setFailure((e as Error).message); setStarting(false); }
  };
  const sides = p.photos.filter(x => x.required), extra = p.photos.filter(x => !x.required);
  const scanned = !!p.scan && !!p.model && !generating;
  // demo mode: one click attaches the pitcher's five photos, so the pitch skips adding them one by one
  const demoPhotos = demoOn && isDemoRun(p.id) && !scanned && !p.model
    && !(sides.every(x => x.url) && extra.some(x => x.view === "bottom" && x.url));
  const attachDemo = () => {
    if (attachDemoPhotos(p.id)) getJson<SellerProduct>(`/api/seller/products/${p.id}`).then(setFresh, e => setFailure((e as Error).message));
  };
  // the bar shows once it has something to do: building, ready to build, or the photos are in and something else is missing
  const bar = !scanned && (generating || p.can_generate || sides.every(x => x.url));
  // the scan runs on a LiDAR iPhone: there the tile opens the app, on a laptop a QR code; Android has no Object Capture
  const scanTile = device !== "android";
  const tile = "flex h-[84px] flex-col items-center justify-center gap-1.5 rounded-2xl bg-surface text-[14px] font-bold ring-inset hover:ring-ink";

  return (
    <SellerShell current="photos" product={p} title="Product photos" sub="Step 2 of 4">
      {demoPhotos && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl bg-ink px-4 py-3 text-white">
          <p className="text-sm"><b>Demo mode.</b> Attach the pitcher&rsquo;s 5 photos in one click: front, left, back, right and bottom.</p>
          <button type="button" onClick={attachDemo} className="h-10 rounded-xl bg-white px-4 text-sm font-bold text-ink">Attach demo photos</button>
        </div>
      )}
      {/* the ways in; the camera is the suggested one, unless the model is already a scan */}
      {SHOWCASE ? <p className="text-sm text-muted">Run TrueSize locally to upload photos or scans.</p> : <nav aria-label="Add the photos" className={`grid gap-2 ${scanTile ? "grid-cols-3 sm:max-w-md" : "grid-cols-2 sm:max-w-sm"}`}>
        {([
          { href: `/seller/${p.id}/capture`, Icon: CameraIcon, title: "Camera", label: "Take the photos with the camera", main: !scanned },
          { href: `/seller/${p.id}/upload`, Icon: UploadIcon, title: "Upload", label: "Upload photos you already have", main: false },
        ]).map(({ href, Icon, title, label, main }) => (
          <Link key={title} href={href} aria-label={label}
            className={`${tile} ${main ? "text-brand ring-[1.5px] ring-brand" : "ring-1 ring-card-line"}`}>
            <Icon size={24} />
            <span className={main ? "text-brand" : "text-ink"}>{title}</span>
          </Link>
        ))}
        {/* a sheet, not the bare app link: without the app installed, Safari only says "the address is invalid" */}
        {scanTile && (
          <button type="button" onClick={() => setScanSheet(true)} aria-label="Scan it in 3D" className={`${tile} ring-1 ring-card-line`}>
            <ScanIcon size={24} /><span>3D scan</span>
          </button>)}
      </nav>}
      {!SHOWCASE && <ScanSheet productId={p.id} open={scanSheet} onClose={() => setScanSheet(false)} device={device}
        onUploaded={d => { setFresh(d); setScanSheet(false); }} />}

      {scanned ? (
        <>
          <YourScan p={p} />
          {/* photos added after a scan stay visible, and can still become the model (Use photos, below) */}
          {sides.some(x => x.url) && <YourPhotos sides={sides} extra={extra} />}
        </>
      ) : (
        <>
          <YourPhotos sides={sides} extra={extra} />

          <section className="rounded-2xl bg-surface p-4 ring-1 ring-inset ring-card-line">
            <h2 className="mb-3 text-[17px] font-bold">Good photos</h2>
            <PhotoTips compact />
          </section>

          {!SHOWCASE && <SizeSlot product={p} onChange={setFresh} />}
        </>
      )}

      {failure && <Notice tone="error">{failure}</Notice>}
      {generating && <Notice tone="info">A 3D model is being generated for this listing. New photos are used the next time you generate.</Notice>}
      {!p.worker_online && !generating && p.can_generate && (
        <Notice tone="warn">The 3D generator is offline right now. You can still start: your job waits in the queue and begins when the generator comes back.</Notice>
      )}

      {scanned && (
        <div className="sticky bottom-0 -mx-3 flex flex-wrap items-center justify-between gap-3 border-t border-line bg-surface px-4 py-3 sm:mx-0 sm:rounded-2xl sm:border sm:border-card-line">
          <p className={`flex items-center gap-2 text-sm font-semibold ${p.scan!.match === false ? "text-bad" : "text-ok-text"}`}>
            {p.scan!.match === false ? "Sizes differ" : <><CheckIcon size={16} />3D model ready</>}
          </p>
          <div className="flex gap-2">
            {p.can_generate && (
              <button onClick={start} disabled={starting} className="h-12 rounded-xl border border-line px-4 text-sm font-semibold hover:border-ink disabled:opacity-45">
                {starting ? "Starting…" : "Use photos"}
              </button>
            )}
            <Link href={`/seller/${p.id}/review`} className="grid h-12 place-items-center rounded-xl bg-brand px-6 text-sm font-bold text-white hover:bg-brand-dark">Review</Link>
          </div>
        </div>
      )}
      {bar && <div className="sticky bottom-0 -mx-3 flex flex-wrap items-center justify-between gap-3 border-t border-line bg-surface px-4 py-3 sm:mx-0 sm:rounded-2xl sm:border sm:border-card-line">
        <div className="min-w-0 text-sm">
          {p.missing.length
            ? <><p className="font-semibold">Before you can generate:</p><ul className="text-muted">{p.missing.map(m => <li key={m}>· {m}</li>)}</ul></>
            : <p className="flex items-center gap-2 font-semibold text-ok-text"><CheckIcon size={16} />Ready to build the 3D model</p>}
        </div>
        {generating
          ? <button onClick={() => router.push(`/seller/${p.id}/generate`)} className="h-12 rounded-xl bg-brand px-6 text-sm font-bold text-white">View progress</button>
          : <button onClick={start} disabled={!p.can_generate || starting} className="h-12 rounded-xl bg-brand px-6 text-sm font-bold text-white hover:bg-brand-dark disabled:opacity-45">
              {starting ? "Starting…" : p.model ? "Generate again with these photos" : "Generate 3D model"}
            </button>}
      </div>}
    </SellerShell>
  );
}
