"use client";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useApi, type ProductCard } from "@/lib/api";
import { cm, rm } from "@/lib/format";
import { fitId, fitLine, useGapFits, type FitLine } from "@/lib/gapFit";
import { inSentence, useRooms } from "@/lib/room";
import { ArIcon, CheckIcon, ChevronIcon, CrossIcon, CubeIcon, RoomIcon, RulerIcon } from "./icons";
import { badgeLong } from "./TrustBadge";

/** Shop card: a clean photo, then the name, the price and the width. No badge on the card: the size label
 *  lives on the product page, and screen readers hear it here as hidden text. */
/** fit: the line for the buyer's saved gap, when they have one */
function Card({ p, fit }: { p: ProductCard; fit: FitLine | null }) {
  const sized = p.badge && p.badge !== "stated" && p.size_mm ? Math.max(p.size_mm[0], p.size_mm[1]) : null;
  return (
    <Link href={`/product/${p.id}`}
      className="group flex flex-col overflow-hidden rounded-[14px] bg-surface ring-1 ring-inset ring-card-line transition hover:ring-line sm:rounded-2xl">
      <div className="relative aspect-square bg-surface">
        {p.cover_url
          // eslint-disable-next-line @next/next/no-img-element
          ? <img src={p.cover_url} alt="" loading="lazy" className="h-full w-full object-contain p-1 transition-transform group-hover:scale-[1.02]" />
          : <div className="grid h-full place-items-center bg-page text-muted"><CubeIcon size={40} /></div>}
      </div>
      <div className="flex flex-1 flex-col gap-1.5 px-2.5 pb-3 pt-2">
        <h3 className="line-clamp-2 text-[13.5px] font-semibold leading-[1.3]">{p.title}</h3>
        <div className="mt-auto flex flex-wrap items-baseline justify-between gap-x-1.5 pt-0.5">
          <span className="num text-base font-extrabold text-price">{rm(p.price)}</span>
          {sized != null && (
            <span className="num whitespace-nowrap text-[12.5px] font-semibold text-muted">
              <span className="sr-only">Width {cm(sized)}. {badgeLong(p.badge!)}.{p.has_3d ? " Can be placed in your room at real size." : ""}</span>
              <span aria-hidden="true">{cm(sized)} wide</span>
            </span>
          )}
        </div>
        {fit && (
          <p className={`flex items-center gap-1 text-[12.5px] font-bold ${fit.tone === "fits" ? "text-ok-text" : fit.tone === "no" ? "text-bad" : "text-muted"}`}>
            {fit.tone === "no" ? <CrossIcon size={14} strokeWidth={3} /> : <CheckIcon size={14} strokeWidth={3} />}{fit.text}
          </p>
        )}
      </div>
    </Link>
  );
}

function Hero() {
  const steps = [
    { Icon: CubeIcon, title: "Turn it around", text: "Rotate and zoom the 3D model." },
    { Icon: ArIcon, title: "Place it in your room", text: "At real size, with no app to install." },
    { Icon: RulerIcon, title: "Know the real size", text: "Measured against the seller's size." },
  ];
  return (
    <section className="rounded-2xl bg-surface p-5 ring-1 ring-inset ring-card-line sm:p-6">
      <h1 className="max-w-2xl text-[24px] font-extrabold leading-tight tracking-tight sm:text-[28px]">
        See it in your room at real size, before you buy.
      </h1>
      <ul className="mt-4 grid gap-3 sm:grid-cols-3 sm:gap-4">
        {steps.map(({ Icon, title, text }) => (
          <li key={title} className="flex items-center gap-3">
            <span className="grid h-8 w-8 shrink-0 place-items-center rounded-full bg-brand-soft text-brand-dark"><Icon size={18} /></span>
            <div><p className="text-sm font-bold">{title}</p><p className="text-[13px] text-muted">{text}</p></div>
          </li>
        ))}
      </ul>
    </section>
  );
}

export default function Catalogue() {
  const params = useSearchParams();
  const q = params.get("q") || "";
  const category = params.get("category") || "";
  const query = new URLSearchParams();
  if (q) query.set("q", q);
  if (category) query.set("category", category);
  const { data, error, loading, reload } = useApi<{ items: ProductCard[] }>(`/api/products${query.size ? `?${query}` : ""}`);
  const cats = useApi<{ items: { name: string; count: number }[] }>("/api/categories");
  // the buyer's saved gap: every card says whether it fits, from the backend's fit check
  const rooms = useRooms();
  const room = rooms?.current ?? null;
  const gap = room?.gap ?? null;
  const asks = data?.items.filter(p => p.has_3d && p.badge && p.badge !== "stated" && p.size_mm)
    .map(p => ({ id: p.id, variantId: null, size: p.size_mm })) ?? null;
  const fits = useGapFits(gap ? asks : null, gap);

  const href = (cat: string) => {
    const n = new URLSearchParams();
    if (q) n.set("q", q);
    if (cat) n.set("category", cat);
    return n.size ? `/?${n}` : "/";
  };
  const chip = (active: boolean) =>
    `grid h-11 shrink-0 place-items-center rounded-[10px] px-4 text-[13.5px] ${active
      ? "bg-ink font-bold text-white"
      : "bg-surface font-semibold text-ink ring-1 ring-inset ring-line hover:ring-ink"}`;
  const filtered = !!(q || category);

  return (
    <div className="mx-auto max-w-6xl space-y-4 px-4 py-4 sm:py-5">
      {!filtered && <Hero />}

      {rooms && !filtered && (
        <Link href={room ? `/room/${room.id}` : "/room"}
          className="flex items-center gap-3 rounded-[14px] bg-surface p-3 ring-1 ring-inset ring-card-line hover:ring-line">
          <span className="grid h-[52px] w-[52px] shrink-0 place-items-center rounded-[10px] bg-sunken text-ink"><RoomIcon size={26} /></span>
          <span className="min-w-0 flex-1">
            <span className="block text-[15px] font-bold">{room ? `For your ${inSentence(room.name, "room")}` : "Add your room"}</span>
            <span className="num block truncate text-[13px] text-muted">
              {room && gap ? `Showing what fits your ${Math.round(gap.w * 10) / 10} cm gap` : room ? "Add a gap to see what fits" : "See what fits before you buy"}
            </span>
          </span>
          <ChevronIcon size={18} className="shrink-0 text-muted" />
        </Link>
      )}

      <nav aria-label="Categories" className="no-scrollbar -mx-4 flex gap-2 overflow-x-auto px-4 sm:mx-0 sm:flex-wrap sm:px-0">
        <Link href={href("")} className={chip(!category)} aria-current={!category ? "page" : undefined}>All</Link>
        {(cats.data?.items ?? []).map(c => (
          <Link key={c.name} href={href(c.name)} className={chip(category === c.name)} aria-current={category === c.name ? "page" : undefined}>
            <span>{c.name}{c.count > 0 && <span className="num ml-1.5 font-medium opacity-70">{c.count}</span>}</span>
          </Link>
        ))}
      </nav>

      <section aria-live="polite">
        <h2 className="mb-3 text-[17px] font-bold">
          {q ? `Results for “${q}”` : category || "All products"}
          {category && q ? ` in ${category}` : ""}
        </h2>
        {loading && (
          <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5">
            {Array.from({ length: 5 }, (_, i) => <div key={i} className="skeleton aspect-[3/4.2] rounded-[14px]" />)}
          </div>
        )}
        {error && (
          <div className="rounded-2xl bg-surface p-8 text-center ring-1 ring-inset ring-card-line">
            <p className="font-bold">The shop could not be loaded</p>
            <p className="mt-1 text-sm text-muted">The shop server did not answer. Check that it is running, then try again.</p>
            <button onClick={reload} className="mt-4 h-12 rounded-xl bg-brand px-6 text-[15px] font-bold text-white hover:bg-brand-dark">Try again</button>
          </div>
        )}
        {data && data.items.length === 0 && (
          <div className="rounded-2xl bg-surface p-10 text-center ring-1 ring-inset ring-card-line">
            <p className="font-bold">{filtered ? "No products match" : "No products yet"}</p>
            <p className="mt-1 text-sm text-muted">
              {filtered ? "Try another word or category." : "Listings appear here once a seller publishes them."}
            </p>
            {filtered
              ? <Link href="/" className="mt-4 inline-grid h-12 place-items-center rounded-xl px-6 text-[15px] font-bold ring-[1.5px] ring-inset ring-ink">Show all products</Link>
              : <Link href="/seller/new" className="mt-4 inline-grid h-12 place-items-center rounded-xl bg-brand px-6 text-[15px] font-bold text-white hover:bg-brand-dark">List your first product</Link>}
          </div>
        )}
        {data && data.items.length > 0 && (
          <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5">
            {data.items.map(p => <Card key={p.id} p={p} fit={gap ? fitLine(fits[fitId(p.id, null)], p.badge) : null} />)}
          </div>
        )}
      </section>
    </div>
  );
}
