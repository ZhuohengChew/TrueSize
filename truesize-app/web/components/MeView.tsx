"use client";
import { roomHref } from "@/lib/showcase-mode";
import Link from "next/link";
import { useEffect } from "react";
import { useApi, type ProductCard } from "@/lib/api";
import { useCart } from "@/lib/cart";
import { fitId, fitLine, useGapFits } from "@/lib/gapFit";
import { rm } from "@/lib/format";
import { inSentence, useRooms } from "@/lib/room";
import { removeSaved, savedKey, useSaved } from "@/lib/saved";
import RoomCard from "@/components/RoomCard";
import { CartIcon, CheckIcon, ChevronIcon, CrossIcon, CubeIcon, HeartIcon, PersonIcon, RoomIcon, StoreIcon } from "@/components/icons";

function Row({ href, Icon, label, hint, bare }: { href: string; Icon: typeof RoomIcon; label: string; hint?: string; bare?: boolean }) {
  return (
    <Link href={href} className={`flex min-h-16 items-center gap-3 px-4 py-3 hover:bg-page ${bare ? "" : "rounded-[14px] bg-surface ring-1 ring-inset ring-card-line"}`}>
      <span className="grid h-8 w-8 shrink-0 place-items-center rounded-full bg-brand-soft text-brand-dark"><Icon size={18} /></span>
      <span className="min-w-0 flex-1">
        <span className="block text-[15px] font-bold">{label}</span>
        {hint && <span className="block truncate text-[13px] text-muted">{hint}</span>}
      </span>
      <ChevronIcon size={18} className="shrink-0 text-muted" />
    </Link>
  );
}

/** Me: the buyer's own corner. There are no accounts yet, so it shows what a guest has: the rooms saved in this
 *  browser, the cart and selling. Orders join when checkout is built. savedOnly: the Saved page (the header's
 *  heart), with only the saved list, empty or not. */
export default function MeView({ savedOnly = false }: { savedOnly?: boolean }) {
  const { count } = useCart();
  const rooms = useRooms();
  const current = rooms?.current ?? null;
  const gap = current?.gap ?? null;
  const stored = useSaved();
  // today's name and price for every saved product (one price, whatever the colour); the label and size of its own
  // colour too, while another colour keeps the photo, label and size it was saved with
  const live = useApi<{ items: ProductCard[] }>(stored?.length ? "/api/products" : null);
  const saved = stored?.map(s => {
    const c = live.data?.items.find(p => p.id === s.id);
    if (!c) return s;
    return s.variantId == null
      ? { ...s, title: c.title, price: c.price, cover_url: c.cover_url, badge: c.badge, size_mm: c.badge && c.badge !== "stated" ? c.size_mm : null }
      : { ...s, title: c.title, price: c.price };
  }) ?? null;
  const measured = (saved ?? []).filter(s => s.size_mm && s.badge && s.badge !== "stated");
  const ready = !!stored && (!stored.length || !live.loading);
  const fits = useGapFits(gap && ready ? measured.map(s => ({ id: s.id, variantId: s.variantId, size: s.size_mm })) : null, gap);
  // the header's heart links to #saved: scroll again once the rooms above it have their real height
  useEffect(() => {
    if (rooms && ready && location.hash === "#saved") document.getElementById("saved")?.scrollIntoView();
  }, [rooms, ready]);
  /** what the saved product means for the room the shop uses */
  const status = (s: (typeof measured)[number] | NonNullable<typeof saved>[number]) => {
    if (!s.size_mm || !s.badge || s.badge === "stated") return { tone: "muted", text: "Size not measured yet" };
    if (!gap) return { tone: "muted", text: "Add a gap to check the fit" };
    const r = fits[fitId(s.id, s.variantId)];
    if (!r) return { tone: "muted", text: "Checking the fit…" };
    const line = fitLine(r, s.badge);
    if (!line) return { tone: "muted", text: "Fit could not be checked" };
    const space = `your ${inSentence(gap.name)}`;
    return line.tone === "fits" ? { tone: "fits", text: `Fits ${space}` } : line.tone === "likely" ? { tone: "likely", text: `Likely fits ${space}` } : { tone: "no", text: line.text };
  };
  const rows = [
    { href: "/cart", Icon: CartIcon, label: count ? `Cart (${count})` : "Cart" },
    { href: "/seller", Icon: StoreIcon, label: "Seller Mode" },
  ] as const;
  return (
    <div className="mx-auto max-w-3xl space-y-4 px-4 py-5">
      {savedOnly ? <h1 className="text-[28px] font-extrabold leading-tight tracking-tight">Saved</h1> : <>
      <div className="flex items-center gap-3">
        <span className="grid h-14 w-14 shrink-0 place-items-center rounded-full bg-sunken text-ink"><PersonIcon size={28} /></span>
        <div>
          <h1 className="text-[28px] font-extrabold leading-tight tracking-tight">Me</h1>
          <p className="text-sm text-muted">Guest Mode</p>
        </div>
      </div>
      <section aria-labelledby="rooms-title" className="space-y-2">
        <div className="flex items-center justify-between">
          <h2 id="rooms-title" className="text-[17px] font-bold">My rooms</h2>
          <Link href="/room" className="grid h-11 place-items-center text-[13.5px] font-bold text-price">{rooms?.rooms.length ? "See all" : "Add room"}</Link>
        </div>
        {!rooms ? <div className="skeleton h-[104px] rounded-[14px]" />
          : rooms.rooms.length > 0
            // the room the shop uses comes first
            ? [current!, ...rooms.rooms.filter(r => r.id !== current?.id)].slice(0, 2).map(r => <RoomCard key={r.id} room={r} active={r.id === current?.id} />)
            : <Row href="/room" Icon={RoomIcon} label="Manage Rooms" />}
        {current && !current.gap && <Row href={roomHref(current.id)} Icon={RoomIcon} label="Add a gap" hint="Then we'll check what fits" />}
      </section>
      </>}
      <section id="saved" aria-labelledby={savedOnly ? undefined : "saved-title"} aria-label={savedOnly ? "Saved products" : undefined} className="scroll-mt-24 space-y-2">
        {!savedOnly && <h2 id="saved-title" className="text-[17px] font-bold">Saved</h2>}
        {/* the heart says how to save; empty, the list only says so */}
        {!saved ? <div className="skeleton h-16 rounded-[14px]" /> : saved.length === 0 ? (
          <p className="flex items-center gap-3 rounded-[14px] bg-surface px-4 py-3 text-sm text-muted ring-1 ring-inset ring-card-line">
            <HeartIcon size={20} className="shrink-0 text-ink" />Nothing saved yet
          </p>
        ) : (
          <ul className="divide-y divide-rule overflow-hidden rounded-2xl bg-surface ring-1 ring-inset ring-card-line">
            {saved.map(s => {
              const st = status(s);
              return (
                <li key={savedKey(s)} className="flex items-center gap-3 px-3 py-2.5">
                  <Link href={`/product/${s.id}${s.variantId != null ? `?colour=${s.variantId}` : ""}`} className="flex min-w-0 flex-1 items-center gap-3">
                    <span className="grid h-12 w-12 shrink-0 place-items-center overflow-hidden rounded-[10px] bg-surface ring-1 ring-inset ring-card-line">
                      {/* eslint-disable-next-line @next/next/no-img-element */}
                      {s.cover_url ? <img src={s.cover_url} alt="" className="h-full w-full object-contain" /> : <CubeIcon size={22} />}
                    </span>
                    <span className="min-w-0 flex-1">
                      <span className="line-clamp-1 text-[13.5px] font-semibold">{s.title}</span>
                      {s.colour && (
                        <span className="flex items-center gap-1.5 text-[12px] text-muted">
                          <span aria-hidden="true" className="h-2.5 w-2.5 shrink-0 rounded-full ring-1 ring-inset ring-ink/15" style={{ background: s.colour.hex ?? "transparent" }} />
                          {s.colour.name}
                        </span>
                      )}
                      <span className={`flex items-center gap-1 text-[12.5px] font-bold ${st.tone === "fits" ? "text-ok-text" : st.tone === "no" ? "text-bad" : "text-muted"}`}>
                        {st.tone === "fits" || st.tone === "likely" ? <CheckIcon size={13} strokeWidth={3} /> : st.tone === "no" ? <CrossIcon size={13} strokeWidth={3} /> : null}{st.text}
                      </span>
                    </span>
                    <span className="num shrink-0 text-sm font-extrabold text-price">{rm(s.price)}</span>
                  </Link>
                  <button onClick={() => removeSaved(s)} aria-label={`Remove ${s.title}${s.colour ? ` in ${s.colour.name}` : ""} from saved`} className="grid h-11 w-11 shrink-0 place-items-center rounded-xl text-brand hover:bg-page">
                    <HeartIcon size={20} filled />
                  </button>
                </li>
              );
            })}
          </ul>
        )}
      </section>
      {!savedOnly && (
        <ul className="divide-y divide-rule overflow-hidden rounded-2xl bg-surface ring-1 ring-inset ring-card-line">
          {rows.map(r => <li key={r.href}><Row {...r} bare /></li>)}
        </ul>
      )}
    </div>
  );
}
