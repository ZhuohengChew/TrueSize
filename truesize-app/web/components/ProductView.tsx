"use client";
import { SHOWCASE, roomHref } from "@/lib/showcase-mode";
import Link from "next/link";
import { useParams, useRouter, useSearchParams } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { optionsOf, useApi, type FitResult, type Option, type Product } from "@/lib/api";
import { addToCart } from "@/lib/cart";
import { cm, rm, sizeLine, surfaceFor, WDH } from "@/lib/format";
import { fitId, useGapFits } from "@/lib/gapFit";
import { inSentence, placeInRoom, setPending, useRooms } from "@/lib/room";
import { isSame, toggleSaved, useSaved } from "@/lib/saved";
import ArSheet, { QrCard } from "./ArSheet";
import FitCheck, { FitRow } from "./FitCheck";
import { ArIcon, ChevronIcon, CubeIcon, HeartIcon, ImageIcon, RoomIcon, StoreIcon } from "./icons";
import ModelStage, { type ViewerElement } from "./ModelStage";
import { isAndroid, isMobileDevice, nativeArLink } from "@/lib/nativeAr";
import Sheet from "./Sheet";
import { BadgeSheet, BadgeStatus } from "./TrustBadge";

const VIEW_NAME: Record<string, string> = { front: "Front", left: "Left", back: "Back", right: "Right", top: "Top", bottom: "Bottom" };

/** A white block on the phone (full width, on the paper ground); a card on the laptop. */
const BLOCK = "bg-surface px-4 py-4 md:rounded-2xl md:ring-1 md:ring-inset md:ring-card-line";

function Photos({ product, index, onIndex, jump }: {
  product: Product; index: number; onIndex: (n: number) => void; jump: { n: number; seq: number } | null;
}) {
  const strip = useRef<HTMLDivElement>(null);
  const start = useRef(index);
  // back from the 3D view: open on the photo that was showing
  useEffect(() => { const el = strip.current; if (el) el.scrollTo({ left: start.current * el.clientWidth }); }, []);
  // a thumbnail was tapped
  useEffect(() => { const el = strip.current; if (el && jump) el.scrollTo({ left: jump.n * el.clientWidth, behavior: "smooth" }); }, [jump]);
  if (!product.photos.length) {
    return <div className="grid h-full place-items-center text-sm text-muted">No photos for this listing</div>;
  }
  return (
    <div className="relative h-full">
      <div
        ref={strip}
        onScroll={e => {
          const n = Math.round(e.currentTarget.scrollLeft / e.currentTarget.clientWidth);
          if (n !== index) onIndex(n);
        }}
        className="no-scrollbar flex h-full snap-x snap-mandatory overflow-x-auto"
      >
        {product.photos.map(p => (
          // eslint-disable-next-line @next/next/no-img-element
          <img key={p.view} src={p.url} alt={`${product.title}, ${VIEW_NAME[p.view] ?? p.view} view`} className="h-full w-full shrink-0 snap-center bg-surface object-contain" />
        ))}
      </div>
      <span className="num absolute bottom-[22px] right-3 grid h-6 place-items-center rounded-xl bg-ink/60 px-2.5 text-xs font-semibold text-white">
        {Math.min(index, product.photos.length - 1) + 1}/{product.photos.length}
      </span>
    </div>
  );
}

/** Colour swatches. Each colour has its own 3D model, built from photos of that colour. */
function Colours({ options, pick, onPick, compareHref }: {
  options: Option[]; pick: Option; onPick: (key: string) => void; compareHref: string;
}) {
  return (
    <section className={BLOCK} aria-label="Colour">
      <div className="flex items-center justify-between gap-2">
        <h2 className="text-[17px] font-bold">Colour <span className="font-medium text-muted">{pick.name}</span></h2>
        <Link href={compareHref} className="grid h-11 place-items-center text-[13.5px] font-bold text-price">Compare colours</Link>
      </div>
      <div className="mt-1 flex flex-wrap gap-2" role="radiogroup" aria-label="Colour">
        {options.map(o => (
          <button key={o.key} role="radio" aria-checked={o.key === pick.key} onClick={() => onPick(o.key)}
            className={`flex h-11 items-center gap-2 rounded-[10px] bg-surface px-3 text-sm font-semibold ring-inset ${o.key === pick.key ? "ring-[1.5px] ring-ink" : "ring-1 ring-line hover:ring-ink"}`}>
            <span className="h-5 w-5 shrink-0 rounded-full border border-black/15" style={{ background: o.hex ?? "#ddd" }} />
            {o.name}
          </button>
        ))}
      </div>
      <p className="mt-2 text-[13px] text-muted">Each colour has its own 3D model, made from photos of that colour.</p>
    </section>
  );
}

function Skeleton() {
  return (
    <div className="mx-auto max-w-6xl md:px-4 md:py-5">
      <div className="grid gap-2 md:grid-cols-[minmax(0,1.1fr)_minmax(0,1fr)] md:gap-8">
        <div className="skeleton aspect-square w-full md:rounded-2xl" />
        <div className="space-y-3 p-4 md:p-0">
          <div className="skeleton h-7 w-4/5 rounded-lg" /><div className="skeleton h-9 w-2/5 rounded-lg" />
          <div className="skeleton h-[60px] w-full rounded-[14px]" /><div className="skeleton h-40 w-full rounded-2xl" />
        </div>
      </div>
    </div>
  );
}

function Problem({ title, text, onRetry }: { title: string; text: string; onRetry?: () => void }) {
  return (
    <div className="mx-auto max-w-md px-4 py-20 text-center">
      <h1 className="text-lg font-bold">{title}</h1>
      <p className="mt-2 text-sm text-muted">{text}</p>
      <div className="mt-5 flex justify-center gap-3">
        {onRetry && <button onClick={onRetry} className="h-12 rounded-xl bg-brand px-6 text-[15px] font-bold text-white hover:bg-brand-dark">Try again</button>}
        <Link href="/" className="grid h-12 place-items-center rounded-xl px-6 text-[15px] font-bold ring-[1.5px] ring-inset ring-ink">Back to shop</Link>
      </div>
    </div>
  );
}

export default function ProductView() {
  const { id } = useParams<{ id: string }>();
  const arParam = useSearchParams().get("ar");
  // "1": arrived from the laptop QR code. "web": the buyer chose in-browser AR on the app page.
  const wantsAr = arParam === "1" || arParam === "web";
  const browserAr = arParam === "web";
  const { data: product, error, loading, reload } = useApi<Product>(`/api/products/${id}`);

  const colourParam = useSearchParams().get("colour");
  const [picked, setPicked] = useState<string | null>(null);
  const viewer = useRef<ViewerElement | null>(null);
  const [tab, setTab] = useState<"3d" | "photos" | null>(null);
  const [photoAt, setPhotoAt] = useState(0);
  const [jump, setJump] = useState<{ n: number; seq: number } | null>(null);
  const [canAR, setCanAR] = useState<boolean | null>(null);
  const [arOpen, setArOpen] = useState(false);
  const [starting, setStarting] = useState(false);
  const [badgeOpen, setBadgeOpen] = useState(false);
  const [fitOpen, setFitOpen] = useState(false);
  // the last fit answer, for the colour it was asked on: each colour has its own measured model
  // result null: the buyer typed a check that failed. Either way the saved gap's answer no longer stands in for it.
  const [fit, setFit] = useState<{ key: string; result: FitResult | null } | null>(null);
  const [toast, setToast] = useState<string | null>(null);
  const autoOpened = useRef(false);
  const router = useRouter();

  // the buyer's saved gap (My room): the fit row answers for it before anything is typed
  const rooms = useRooms();
  const room = rooms?.current ?? null;
  const gap = room?.gap ?? null;
  const top = product ? pickOf(product, picked ?? colourParam) : null;
  const gapAsk = product && top?.model && top.stated_mm
    ? [{ id: product.id, variantId: top.key === "base" ? null : Number(top.key), size: [top.model.length_mm, top.model.width_mm, top.model.height_mm] as [number, number, number] }]
    : null;
  const gapFits = useGapFits(gap ? gapAsk : null, gap);
  const saved = useSaved();

  const say = useCallback((msg: string) => { setToast(msg); }, []);
  useEffect(() => {
    if (!toast) return;
    const t = setTimeout(() => setToast(null), 2600);
    return () => clearTimeout(t);
  }, [toast]);

  const onReady = useCallback((el: ViewerElement) => {
    viewer.current = el;
    // Any Android phone can use the AR app, even when Chrome itself has no AR.
    const can = el.canActivateAR || (!SHOWCASE && isAndroid());
    setCanAR(can);
    // arrived from the laptop QR code or the app page: go straight to the AR steps
    if (wantsAr && can && !autoOpened.current) { autoOpened.current = true; setArOpen(true); }
  }, [wantsAr]);

  // the model did not load: a phone shows "AR does not open" instead of waiting for it forever
  const onFail = useCallback(() => setCanAR(false), []);

  const onArStatus = useCallback((status: string) => {
    if (status === "failed") { setStarting(false); say("AR could not start on this phone. You can still use the 3D view."); }
    if (status === "session-started" || status === "not-presenting") { setStarting(false); setArOpen(false); }
  }, [say]);

  const startAr = useCallback(async () => {
    const el = viewer.current;
    if (!el) return;
    setStarting(true);
    const glb = (product && pickOf(product, picked ?? colourParam).model?.glb_url) || null;
    if (!SHOWCASE && isAndroid() && !browserAr && glb && product) {
      // native app: anchored to the floor, so it stays put at 100% size
      window.location.href = nativeArLink(glb, product.title);
      setTimeout(() => { setStarting(false); setArOpen(false); }, 3000);
      return;
    }
    try { await el.activateAR(); } catch { say("AR could not start on this phone."); }
    // In-browser AR reports its state (onArStatus). Quick Look and Scene Viewer take over the screen
    // without telling us, so the sheet also resets by itself.
    setTimeout(() => { setStarting(false); setArOpen(false); }, 8000);
  }, [say, product, browserAr, picked, colourParam]);

  if (loading) return <Skeleton />;
  if (error?.status === 404) return <Problem title="This product is not available" text="It may have been removed, or the link is wrong." />;
  if (error || !product) return <Problem title="The product could not be loaded" text="The shop server did not answer. Check that it is running, then try again." onRetry={reload} />;

  const options = optionsOf(product);
  const pick = pickOf(product, picked ?? colourParam);
  // the product as shown in the chosen colour: its own model, photos, badge and quality report
  const view: Product = { ...product, model: pick.model, photos: pick.photos, badge: pick.badge,
    badge_info: pick.badge_info, qa: pick.qa, stated_mm: pick.stated_mm, edits: pick.edits };
  const m = view.model;
  const shown = tab ?? (m ? "3d" : "photos");
  const size: [number, number, number] | null = m ? [m.length_mm, m.width_mm, m.height_mm] : null;
  const sizeUnknown = !view.stated_mm;
  const arOk = !!m && !sizeUnknown;
  const typed = fit?.key === pick.key;
  const fitResult = typed ? fit.result : null;
  const gapAnswer = gapAsk ? gapFits[fitId(gapAsk[0].id, gapAsk[0].variantId)] : undefined;
  const gapResult = !typed && gapAnswer && gapAnswer !== "error" ? gapAnswer : null;
  const tryInRoom = () => {
    if (!m) return;
    const item = {
      productId: product.id, variantId: pick.key === "base" ? null : Number(pick.key), title: product.title, cover: product.cover_url,
      badge: view.badge, w: Math.max(m.length_mm, m.width_mm) / 10, d: Math.min(m.length_mm, m.width_mm) / 10,
    };
    if (room) {
      const placed = placeInRoom(room.id, item);
      router.push(roomHref(room.id, placed));
    } else {
      setPending(item);  // placed once the buyer has made a room
      router.push("/room?add=1");
    }
  };
  const openAr = () => { setTab("3d"); setArOpen(true); };
  const add = () => { addToCart({ id: product.id, title: product.title, price: product.price, cover_url: product.cover_url }); say("Added to cart"); };
  const price = rm(product.price);
  // the heart is for the colour on screen: each colour is saved on its own
  const variantId = pick.key === "base" ? null : Number(pick.key);
  const isSaved = !!saved?.some(s => isSame(s, { id: product.id, variantId }));
  const many = options.length > 1;
  const save = () => {
    // the colour on screen: its own photo, model, size and label
    const front = pick.photos.find(p => p.view === "front") ?? pick.photos[0];
    const now = toggleSaved({
      id: product.id, title: product.title, price: product.price, badge: pick.badge, variantId,
      cover_url: (variantId != null && front?.thumb_url) || product.cover_url,
      colour: many ? { name: pick.name, hex: pick.hex } : null,
      size_mm: pick.model && pick.stated_mm ? [pick.model.length_mm, pick.model.width_mm, pick.model.height_mm] : null,
    });
    say(now === "failed" ? "This browser would not save it. Private browsing can block saving." : now ? "Saved. Find it on Me" : "Removed from saved");
  };

  return (
    <div className="mx-auto max-w-6xl pb-28 md:px-4 md:py-5 md:pb-10">
      <nav className="hidden items-center gap-1 pb-4 text-[13px] text-muted md:flex" aria-label="Breadcrumb">
        <Link href="/" className="hover:text-ink">Shop</Link><ChevronIcon size={14} />
        <Link href={`/?category=${encodeURIComponent(product.category)}`} className="hover:text-ink">{product.category}</Link>
        <ChevronIcon size={14} /><span className="truncate text-ink">{product.title}</span>
      </nav>

      <div className="grid gap-2 md:grid-cols-[minmax(0,1.1fr)_minmax(0,1fr)] md:items-start md:gap-8">
        {/* media */}
        <div className="space-y-3 md:sticky md:top-[88px]">
          <div className="relative aspect-square w-full overflow-hidden bg-surface md:rounded-2xl md:ring-1 md:ring-inset md:ring-card-line">
            {/* the viewer stays mounted so AR can start from either view */}
            {m && (
              <div className={shown === "3d" ? "h-full" : "pointer-events-none invisible absolute inset-0"}>
                <ModelStage src={m.glb_url} iosSrc={m.usdz_url} alt={`3D model of ${product.title}`} measured={!sizeUnknown} checked={view.badge === "verified"}
                  onReady={onReady} onFail={onFail} onArStatus={onArStatus} />
              </div>
            )}
            {shown === "photos" && (
              <Photos key={pick.key} product={view} index={photoAt} onIndex={setPhotoAt} jump={jump} />
            )}
            {m && view.photos.length > 0 && (
              <button onClick={() => setTab(shown === "3d" ? "photos" : "3d")}
                className="absolute bottom-3 left-3 flex h-11 items-center gap-1.5 rounded-xl border border-line bg-surface pl-2.5 pr-3 text-[13.5px] font-bold text-ink md:bottom-4 md:left-4">
                {shown === "3d" ? <><ImageIcon size={18} />Photos</> : <><CubeIcon size={18} />View in 3D</>}
              </button>
            )}
          </div>
          {view.photos.length > 1 && (
            <div className="no-scrollbar hidden gap-3 overflow-x-auto md:flex">
              {view.photos.map((p, n) => {
                const on = shown === "photos" && n === photoAt;
                return (
                  <button key={p.view} aria-label={`Show ${VIEW_NAME[p.view] ?? p.view} photo`} aria-pressed={on}
                    onClick={() => { setTab("photos"); setPhotoAt(n); setJump(j => ({ n, seq: (j?.seq ?? 0) + 1 })); }}
                    className={`h-16 w-16 shrink-0 overflow-hidden rounded-[10px] bg-surface ring-inset ${on ? "ring-2 ring-ink" : "ring-1 ring-card-line hover:ring-line"}`}>
                    {/* eslint-disable-next-line @next/next/no-img-element */}
                    <img src={p.thumb_url} alt="" className="h-full w-full object-cover" />
                  </button>
                );
              })}
            </div>
          )}
        </div>

        {/* details */}
        <div className="min-w-0 space-y-2 md:space-y-4">
          <section className="flex flex-col gap-2 bg-surface px-4 pb-4 pt-3 md:bg-transparent md:p-0">
            <h1 className="order-2 text-base font-medium leading-snug md:order-1 md:text-[23px] md:font-bold md:leading-tight md:tracking-tight">
              {product.title}
            </h1>
            <div className="order-1 flex flex-wrap items-center gap-x-3 gap-y-2 md:order-2">
              <p className="num flex items-baseline gap-0.5 text-price" aria-label={price}>
                <span aria-hidden="true" className="text-base font-bold">RM</span>
                <span aria-hidden="true" className="text-[28px] font-extrabold tracking-tight">{price.replace(/^RM/, "")}</span>
              </p>
              <span className="hidden h-7 items-center gap-1.5 rounded-lg bg-sunken px-2 text-[13px] font-semibold text-ink/85 md:flex">
                <StoreIcon size={15} />{product.category}
              </span>
              <button onClick={save} aria-pressed={isSaved} aria-label="Save for later" title={isSaved ? "Saved" : "Save"}
                className={`ml-auto grid h-11 w-11 place-items-center rounded-xl ring-1 ring-inset ring-line hover:ring-ink ${isSaved ? "text-brand" : "text-ink"}`}>
                <HeartIcon size={22} filled={isSaved} />
              </button>
            </div>
            <div className="order-3 flex flex-wrap items-center gap-2">
              <span className="flex h-[26px] items-center gap-1.5 rounded-lg bg-sunken px-2 text-[12.5px] font-semibold text-ink/85 md:hidden">
                <StoreIcon size={15} />{product.category}
              </span>
              <span className="num text-[13px] text-muted">{product.sold} sold · {product.stock} in stock</span>
            </div>
          </section>

          {options.length > 1 && (
            <Colours options={options} pick={pick} onPick={k => { setPicked(k); setTab(null); setPhotoAt(0); }}
              compareHref={`/compare?a=${product.id}:${pick.key}&b=${product.id}:${(options.find(o => o.key !== pick.key) ?? pick).key}`} />
          )}

          {arOk && (
            <div className="bg-surface px-4 py-3 md:bg-transparent md:p-0">
              <FitRow result={fitResult ?? gapResult} badge={view.badge} onOpen={() => setFitOpen(true)}
                space={!fitResult && gapResult && gap ? `your ${inSentence(gap.name)}` : undefined} />
              <button onClick={tryInRoom}
                className="mt-2 flex min-h-[60px] w-full items-center gap-3 rounded-[14px] bg-surface px-4 py-2.5 text-left ring-1 ring-inset ring-card-line hover:ring-line">
                <span className="grid h-8 w-8 shrink-0 place-items-center rounded-full bg-brand-soft text-brand-dark"><RoomIcon size={18} /></span>
                <span className="min-w-0 flex-1">
                  <span className="block text-[15px] font-bold">Try it in my room</span>
                  <span className="block truncate text-[13px] text-muted">{room ? `Drag it around your ${inSentence(room.name, "room")} plan` : "Add a room, then drag it around"}</span>
                </span>
                <ChevronIcon size={18} className="shrink-0 text-muted" />
              </button>
            </div>
          )}

          {m && size && (
            <section className={BLOCK} aria-labelledby="size-title">
              <div className="flex flex-wrap items-center justify-between gap-x-3">
                <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
                  <h2 id="size-title" className="text-[17px] font-bold">{sizeUnknown ? "Shape preview" : "Size"}</h2>
                  {!sizeUnknown && view.badge && <BadgeStatus badge={view.badge} stamp />}
                </div>
                {view.badge && (
                  <button onClick={() => setBadgeOpen(true)} className="h-11 text-[13.5px] font-bold text-price">How we check</button>
                )}
              </div>
              {sizeUnknown ? (
                <p className="mt-1 text-sm text-muted">
                  The seller has not entered a measured size yet, so the 3D model shows the shape only.
                  “View in your room” opens for this product once the size is added.
                </p>
              ) : (
                <dl className="num mt-1 text-sm">
                  {WDH.map((k, n) => (
                    <div key={k} className="grid h-[42px] grid-cols-[88px_minmax(0,1fr)] items-center border-b border-rule last:border-0">
                      <dt className="text-muted">{k}</dt>
                      <dd className="font-extrabold">{cm(n === 0 ? Math.max(size[0], size[1]) : n === 1 ? Math.min(size[0], size[1]) : size[2])}</dd>
                    </div>
                  ))}
                </dl>
              )}
            </section>
          )}

          {/* laptop: buy and hand over to a phone */}
          <div className="hidden space-y-4 md:block">
            <div className="flex gap-3">
              <button onClick={add} className="h-[52px] flex-1 rounded-xl bg-brand-soft text-base font-bold text-brand-dark hover:brightness-95">Add to cart</button>
              {arOk && (canAR === true || isMobileDevice()) && (
                <button onClick={openAr} className="flex h-[52px] flex-1 items-center justify-center gap-2 rounded-xl bg-brand text-base font-bold text-white hover:bg-brand-dark">
                  <ArIcon size={20} />View in your room
                </button>
              )}
            </div>
            {arOk && canAR !== true && !isMobileDevice() && <QrCard />}
          </div>

          <section className={BLOCK}>
            <h2 className="text-[17px] font-bold">Product description</h2>
            <p className="mt-2 whitespace-pre-line text-[15px] leading-relaxed text-ink/90">{product.description}</p>
            {product.credit && <p className="mt-3 text-[13px] text-muted">Photos: {product.credit}</p>}
          </section>
        </div>
      </div>

      {/* phone: fixed action bar */}
      <div className="fixed inset-x-0 bottom-0 z-20 flex gap-2 border-t border-line bg-surface px-3 pb-[max(10px,env(safe-area-inset-bottom))] pt-2 md:hidden">
        <button onClick={add} className="h-12 flex-1 rounded-xl bg-brand-soft text-[15px] font-bold text-brand-dark">Add to cart</button>
        {arOk && (
          <button onClick={openAr} className="flex h-12 flex-[1.4] items-center justify-center gap-2 rounded-xl bg-brand text-[15px] font-bold text-white">
            <ArIcon size={20} />View in your room
          </button>
        )}
      </div>

      {arOk && m && size && (
        <ArSheet open={arOpen} onClose={() => setArOpen(false)} canAR={canAR}
          surface={surfaceFor(m.length_mm, product.category)} sizeText={sizeLine(size)} starting={starting} onStart={startAr}
          onNative={SHOWCASE && isAndroid() ? () => { window.location.href = nativeArLink(m.glb_url, product.title); } : undefined} />
      )}
      {arOk && (
        <Sheet open={fitOpen} onClose={() => setFitOpen(false)} title="Will it fit?">
          <FitCheck key={pick.key} productId={product.id} variantId={pick.key === "base" ? null : Number(pick.key)} badge={view.badge}
            result={fitResult ?? gapResult} fromSpace={!fitResult && gapResult && gap ? inSentence(gap.name) : undefined}
            onResult={r => setFit({ key: pick.key, result: r })} />
        </Sheet>
      )}
      <BadgeSheet product={view} open={badgeOpen} onClose={() => setBadgeOpen(false)} />

      <div aria-live="polite" className="pointer-events-none fixed inset-x-0 bottom-24 z-50 flex justify-center px-4 md:bottom-8">
        {toast && <span className="sheet-panel rounded-xl bg-ink px-4 py-2.5 text-sm font-semibold text-white shadow-float">{toast}</span>}
      </div>
    </div>
  );
}

/** The chosen colour, from a tap or a ?colour= link; the product's own colour otherwise. */
function pickOf(p: Product, key: string | null): Option {
  const all = optionsOf(p);
  return all.find(o => o.key === key) ?? all[0];
}
