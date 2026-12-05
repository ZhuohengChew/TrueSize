"use client";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { useDemoMode, warmDemo } from "@/lib/demo";
import { send, useApi, type SellerPhoto, type SellerProduct } from "@/lib/api";
import { isSide, SIDES, VIEW_NAME, type View } from "@/lib/sides";
import { BackIcon, CameraIcon, CheckIcon, PlusIcon, TrashIcon, TurnIcon } from "../icons";
import { uploadPhoto } from "./PhotoStep";
import { LoadState, Notice, SellerShell } from "./Steps";

/** Upload (the seller already has photos): first "Have these 4?" with an example of each side, then one place
 *  per side. Each photo is checked as it lands, the same check as the camera's. */

/** A drawn example of one view of a chair; the backrest is at the back, so it shows on the right from the left. */
function Example({ view, className, label = true }: { view: View; className?: string; label?: boolean }) {
  const legs = (a: number, b: number) => (<><rect x={a} y="74" width="5" height="14" fill="#4b5568" /><rect x={b} y="74" width="5" height="14" fill="#4b5568" /></>);
  const art: Record<View, ReactNode> = {
    front: <><rect x="47" y="40" width="80" height="34" rx="8" fill="#6f7f96" /><rect x="47" y="28" width="80" height="18" rx="6" fill="#8f9db3" />{legs(53, 116)}</>,
    left: <><rect x="62" y="40" width="50" height="34" rx="8" fill="#6f7f96" /><rect x="100" y="24" width="12" height="24" rx="5" fill="#8f9db3" />{legs(66, 103)}</>,
    back: <><rect x="47" y="26" width="80" height="48" rx="8" fill="#5c6a80" />{legs(53, 116)}</>,
    right: <><rect x="62" y="40" width="50" height="34" rx="8" fill="#6f7f96" /><rect x="62" y="24" width="12" height="24" rx="5" fill="#8f9db3" />{legs(66, 103)}</>,
    top: <><rect width="174" height="112" fill="#c9bfb3" /><rect x="47" y="30" width="80" height="58" rx="8" fill="#8f9db3" /><rect x="47" y="22" width="80" height="14" rx="5" fill="#6f7f96" /></>,
    bottom: <><rect width="174" height="112" fill="#c9bfb3" /><rect x="47" y="24" width="80" height="64" rx="8" fill="#5c6a80" />
      {[[56, 33], [118, 33], [56, 79], [118, 79]].map(([cx, cy]) => <circle key={cx * 1000 + cy} cx={cx} cy={cy} r="6" fill="#3b4352" />)}</>,
  };
  return (
    <svg viewBox="0 0 174 112" className={className} role={label ? "img" : undefined} aria-hidden={label ? undefined : true}
      aria-label={label ? `Example ${VIEW_NAME[view].toLowerCase()} photo` : undefined} preserveAspectRatio="xMidYMid slice">
      <rect width="174" height="112" fill="#dfe2e7" /><rect y="74" width="174" height="38" fill="#c9bfb3" />{art[view]}
    </svg>
  );
}

function Row({ product, photo, onChange, queue }: {
  product: SellerProduct; photo: SellerPhoto; onChange: (p: SellerProduct) => void;
  queue: <T>(job: () => Promise<T>) => Promise<T>;
}) {
  const file = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const view = photo.view as View;
  const name = VIEW_NAME[view];
  const optional = !isSide(view);
  const flagged = !!photo.url && !!photo.check && !photo.check.accept;
  const pick = async (f: File | undefined) => {
    if (!f) return;
    if (!f.type.startsWith("image/")) { setError("Choose a photo (JPG, PNG or WebP)."); return; }
    setBusy(true); setError(null);
    try { onChange(await queue(() => uploadPhoto(product.id, view, f))); } catch (e) { setError((e as Error).message); }
    setBusy(false);
    if (file.current) file.current.value = "";
  };
  const choose = () => file.current?.click();
  const remove = async () => {
    setBusy(true); setError(null);
    try { onChange(await queue(() => send<SellerProduct>("DELETE", `/api/seller/products/${product.id}/photos/${view}`))); }
    catch (e) { setError((e as Error).message); }
    setBusy(false);
  };
  const status = busy ? "Checking" : error ? null : !photo.url ? (optional ? "Optional" : "Empty")
    : flagged ? `Retake suggested: ${photo.check!.issues.join(", ")}` : "Good";
  return (
    <div role="group" aria-label={name} className={`flex flex-col gap-2.5 rounded-2xl bg-surface p-3 ${flagged ? "ring-2 ring-inset ring-brand" : "ring-1 ring-inset ring-card-line"}`}>
      <div className="flex items-center gap-3">
        <Example view={view} className="h-12 w-12 shrink-0 rounded-lg opacity-60" />
        {photo.thumb_url
          // eslint-disable-next-line @next/next/no-img-element -- the seller's own photo
          ? <img src={photo.thumb_url} alt={`Your ${name.toLowerCase()} photo`} className="h-16 w-16 shrink-0 rounded-xl object-cover" />
          : <button type="button" onClick={choose} aria-label={`Choose the ${name.toLowerCase()} photo`}
              className="grid h-16 w-16 shrink-0 place-items-center rounded-xl border-2 border-dashed border-line text-muted hover:border-ink"><PlusIcon size={22} /></button>}
        <div className="min-w-0 flex-1">
          <p className="text-[15px] font-extrabold">{name}</p>
          {status && (
            <p className={`text-[13px] font-semibold ${flagged ? "text-brand-dark" : photo.url && !busy ? "flex items-center gap-1 text-ok-text" : "text-muted"}`}>
              {photo.url && !busy && !flagged && <CheckIcon size={14} />}{status}
            </p>
          )}
          {error && <p role="alert" className="text-[13px] text-bad">{error}</p>}
        </div>
        {busy ? <span className="h-7 w-7 animate-spin rounded-full border-[3px] border-line border-t-brand" />
          : !photo.url ? <button type="button" onClick={choose} className="h-11 rounded-xl bg-ink px-4 text-sm font-bold text-white">Choose</button>
          : !flagged && (
            <span className="flex gap-1.5">
              <button type="button" onClick={choose} aria-label={`Replace the ${name.toLowerCase()} photo`} className="grid h-11 w-11 place-items-center rounded-xl bg-page hover:bg-sunken"><TurnIcon size={18} /></button>
              {optional && <button type="button" onClick={remove} aria-label={`Remove the ${name.toLowerCase()} photo`} className="grid h-11 w-11 place-items-center rounded-xl bg-page hover:bg-sunken"><TrashIcon size={17} /></button>}
            </span>
          )}
      </div>
      {flagged && !busy && (
        <div className="flex gap-2">
          {optional && <button type="button" onClick={remove} aria-label={`Remove the ${name.toLowerCase()} photo`} className="grid h-11 w-11 shrink-0 place-items-center rounded-xl ring-1 ring-inset ring-line hover:ring-ink"><TrashIcon size={17} /></button>}
          <button type="button" onClick={choose} className="h-11 flex-1 rounded-xl bg-brand text-sm font-bold text-white hover:bg-brand-dark">Replace</button>
          <Link href={`/seller/${product.id}/capture?view=${view}`} className="flex h-11 flex-1 items-center justify-center gap-1.5 rounded-xl text-sm font-bold ring-1 ring-inset ring-line hover:ring-ink">
            <CameraIcon size={17} />Retake
          </Link>
        </div>
      )}
      <input ref={file} type="file" accept="image/*" hidden onChange={e => pick(e.target.files?.[0])} aria-label={`${name} photo`} />
    </div>
  );
}

export default function UploadStep() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const [demoOn] = useDemoMode();
  useEffect(() => { if (demoOn) warmDemo(); }, [demoOn]);
  const { data, error, loading, reload } = useApi<SellerProduct>(`/api/seller/products/${id}`);
  const [fresh, setFresh] = useState<SellerProduct | null>(null);
  const [ready, setReady] = useState(false); // past "Have these 4?"
  const [starting, setStarting] = useState(false);
  const [failure, setFailure] = useState<string | null>(null);
  // each answer is the whole product: send one photo at a time, so a slow early answer never hides a later photo
  const line = useRef<Promise<unknown>>(Promise.resolve());
  const queue = <T,>(job: () => Promise<T>): Promise<T> => {
    const run = line.current.then(job, job);
    line.current = run.catch(() => {});
    return run;
  };
  // the page stays alive while hidden (cacheComponents): start again from "Have these 4?" next time
  useEffect(() => () => { setFresh(null); setReady(false); setStarting(false); setFailure(null); }, []);
  const p = fresh ?? data;
  if (!p) return <LoadState loading={loading} error={error} onRetry={reload} />;

  const sides = SIDES.map(v => p.photos.find(x => x.view === v)).filter((x): x is SellerPhoto => !!x);
  const extra = p.photos.filter(x => !isSide(x.view));
  const good = sides.filter(x => x.url && (!x.check || x.check.accept)).length;
  const start = async () => {
    // demo mode: the recorded run takes over from the 3D build, so nothing waits on the GPU
    setStarting(true); setFailure(null);
    try {
      await send("POST", `/api/seller/products/${p.id}/${p.model ? "regenerate" : "generate"}`);
      // demo mode: the recorded run is ready at once, so straight on to the review
      router.push(demoOn ? `/seller/${p.id}/review` : `/seller/${p.id}/generate`);
    } catch (e) { setFailure((e as Error).message); setStarting(false); }
  };

  const toPhotos = (
    <Link href={`/seller/${p.id}/photos`} className="-mb-1 flex w-fit items-center gap-1 text-sm font-semibold text-muted hover:text-ink">
      <BackIcon size={16} />Photos
    </Link>
  );

  if (!ready) {
    return (
      <SellerShell current="photos" product={p} title="Upload photos">
        {toPhotos}
        <section className="rounded-2xl bg-surface p-4 ring-1 ring-inset ring-card-line">
          <h2 className="text-xl font-extrabold">Have these 4?</h2>
          <ul className="mt-3 grid grid-cols-2 gap-2.5 sm:grid-cols-4">
            {SIDES.map(v => (
              <li key={v} className="overflow-hidden rounded-xl ring-1 ring-inset ring-card-line">
                <Example view={v} className="block aspect-[174/112] w-full" />
                <p className="px-2.5 py-1.5 text-sm font-extrabold">{VIEW_NAME[v]}</p>
              </li>
            ))}
          </ul>
          <ul aria-label="Each photo" className="mt-3 flex flex-wrap gap-2 text-[13px] font-bold">
            {["Plain background", "Level, not from above", "Whole product"].map(t => (
              <li key={t} className="flex items-center gap-1.5 rounded-full bg-page px-3 py-1.5"><CheckIcon size={15} className="text-ok-text" />{t}</li>
            ))}
          </ul>
        </section>
        <div className="flex flex-col gap-2 sm:flex-row">
          <button onClick={() => setReady(true)} className="h-12 rounded-xl bg-brand px-6 text-base font-bold text-white hover:bg-brand-dark">Yes, choose photos</button>
          <Link href={`/seller/${p.id}/capture`} className="flex h-12 items-center justify-center gap-2 rounded-xl px-6 text-[15px] font-bold ring-1 ring-inset ring-line hover:ring-ink">
            <CameraIcon size={18} />Take them now
          </Link>
        </div>
      </SellerShell>
    );
  }

  return (
    <SellerShell current="photos" product={p} title="Upload photos">
      {toPhotos}
      <div className="flex flex-col gap-2.5">
        {sides.map(x => <Row key={x.view} product={p} photo={x} onChange={setFresh} queue={queue} />)}
      </div>
      {extra.length > 0 && (
        <div className="flex flex-col gap-2.5">
          <h2 className="mt-2 text-[15px] font-bold">Top and bottom <span className="font-normal text-muted">(optional)</span></h2>
          {extra.map(x => <Row key={x.view} product={p} photo={x} onChange={setFresh} queue={queue} />)}
        </div>
      )}
      {failure && <Notice tone="error">{failure}</Notice>}
      <div className="sticky bottom-0 -mx-3 flex items-center justify-between gap-3 border-t border-line bg-surface px-4 py-3 sm:mx-0 sm:rounded-2xl sm:border sm:border-card-line">
        <div className="min-w-0 text-sm">
          <p className="font-bold">{good} of 4 good</p>
          {!p.job?.active && !p.can_generate && good === 4 && p.missing.length > 0 && <p className="text-muted">{p.missing.join(" · ")}</p>}
        </div>
        {p.job?.active
          ? <Link href={`/seller/${p.id}/generate`} className="grid h-12 place-items-center rounded-xl bg-brand px-6 text-sm font-bold text-white">View progress</Link>
          : p.can_generate && (
            <button onClick={start} disabled={starting} className="h-12 rounded-xl bg-brand px-6 text-sm font-bold text-white hover:bg-brand-dark disabled:opacity-45">
              {starting ? "Starting…" : p.model ? "Generate again" : "Build 3D model"}
            </button>
          )}
      </div>
    </SellerShell>
  );
}
