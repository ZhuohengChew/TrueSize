"use client";
import Link from "next/link";
import { useParams, useSearchParams } from "next/navigation";
import { useEffect, useRef, useState, type PointerEvent, type ReactNode } from "react";
import { useApi, type ProductCard } from "@/lib/api";
import { rm } from "@/lib/format";
import { fitId, useGapFits } from "@/lib/gapFit";
import { clampToRoom, findSpot, hitBy, nameOf, shortName, SPARE, stackRows, turnWithStack, verdict, type Rect } from "@/lib/plan";
import { useTopViews } from "@/lib/topView";
import {
  inSentence, offToFloor, placeInRoom, plainName, setActiveRoom, settle, shelfItemOf, shelfPiece, standardOf, updateRoom, useRooms,
  type Furniture, type Placed, type Room, type ShelfItem, type ShelfSize,
} from "@/lib/room";
import FurnitureShelf, { type CarryPhase } from "./FurnitureShelf";
import { BackIcon, BagIcon, ChevronIcon, CrossCircle, CubeIcon, EditIcon, RoomIcon, RulerIcon, TickCircle, TurnIcon } from "./icons";
import RoomPlan, { moved, type StackAsk, type Target } from "./RoomPlan";
import Sheet from "./Sheet";

const f1 = (v: number) => `${Math.round(v * 10) / 10} cm`;
const CARD = "rounded-2xl bg-surface p-4 ring-1 ring-inset ring-card-line";
const field = "h-12 w-full rounded-xl bg-surface px-3.5 text-[15px] outline-none ring-1 ring-inset ring-line focus:ring-ink";
const SMALL_BTN = "inline-flex h-11 items-center gap-1.5 rounded-[10px] px-3 text-[13.5px] font-semibold ring-1 ring-inset ring-line hover:ring-ink";

/** What the plan says about one product where it stands. Honest words: "It fits" only on a checked size.
 *  fresh: it is being dragged over something new to sit on, so it is not on it yet. */
function PlanResult({ room, item, fresh = false }: { room: Room; item: Placed; fresh?: boolean }) {
  const v = verdict(room, item);
  const checked = item.badge === "verified";
  const likely = checked ? null : <p>The size is the seller&apos;s number, so this fit is likely, not checked.</p>;
  let mark: ReactNode, title: string, sub: string, note: ReactNode, soft: string;
  if (v.kind === "blocked") {
    mark = <CrossCircle size={36} fill="var(--color-muted)" />; soft = "bg-sunken";
    title = "Doesn't fit here"; sub = `Hits ${v.by}`; note = <p>Let go and it goes back to the last spot that fits.</p>;
  } else if (v.kind === "on") {
    mark = <TickCircle size={36} fill="var(--color-muted)" />; soft = "bg-sunken";
    title = fresh ? "Put it on top?" : "On top"; sub = fresh ? `Let go to put it on ${v.name}` : `On ${v.name}`;
    const over = v.over ? <p>It is bigger than the top of {v.name}, so it hangs over the edge.</p> : null;
    note = fresh
      ? <><p>You are asked first. Cancel sends it back.</p>{over}</>
      : <><p>It moves with {v.name}. Drag it off to put it back on the floor.</p>{over}</>;
  } else if (v.kind === "tight") {
    mark = <CrossCircle size={36} fill="var(--color-muted)" />; soft = "bg-sunken";
    title = "Too tight here";
    sub = v.short <= 0 ? `Leave ${SPARE} cm free each side` : v.side === "depth" ? `${f1(v.short)} too deep for the gap` : `The gap needs ${f1(v.short)} more`;
    note = v.side === "depth"
      ? <p>Needs {f1(item.d + SPARE)} deep with {SPARE} cm spare behind. Your gap is {f1(room.gap!.d)} deep.</p>
      : <p>Needs {f1(item.w + 2 * SPARE)} with {SPARE} cm spare each side. Your gap is {f1(room.gap!.w)}.</p>;
  } else if (v.kind === "gap") {
    mark = <TickCircle size={36} fill={checked ? undefined : "var(--color-muted)"} />; soft = checked ? "bg-ok-soft" : "bg-sunken";
    title = checked ? "It fits" : "Likely fits";
    sub = Math.abs(v.left - v.right) < 0.05 ? `${f1(v.left)} free each side` : `${f1(v.left)} left, ${f1(v.right)} right`;
    note = <><p>Needs {f1(item.w + 2 * SPARE)} with {SPARE} cm spare each side. Your gap is {f1(room.gap!.w)}.</p>{likely}</>;
  } else {
    mark = <TickCircle size={36} fill={checked ? undefined : "var(--color-muted)"} />; soft = checked ? "bg-ok-soft" : "bg-sunken";
    title = checked ? "It fits here" : "Likely fits here"; sub = "Open floor around it";
    note = <><p>Needs {SPARE} cm spare on every side.</p>{likely}</>;
  }
  return (
    <div role="status" className={`flex flex-col gap-2.5 rounded-[14px] px-4 py-3.5 text-ink ${soft}`}>
      <div className="flex items-center gap-3">
        {mark}
        <div className="min-w-0">
          <p className="text-[22px] font-extrabold leading-tight tracking-tight">{title}</p>
          <p className="num text-sm font-semibold">{sub}</p>
        </div>
      </div>
      <div className={`num space-y-1 border-t pt-2.5 text-[13px] font-medium text-muted ${soft === "bg-ok-soft" ? "border-ok/20" : "border-line"}`}>{note}</div>
    </div>
  );
}

function ActionRow({ icon, label, hint, onClick, href }: { icon: ReactNode; label: string; hint: string; onClick?: () => void; href?: string }) {
  const inner = (
    <>
      <span className="grid h-8 w-8 shrink-0 place-items-center rounded-full bg-brand-soft text-brand-dark">{icon}</span>
      <span className="min-w-0 flex-1">
        <span className="block text-[15px] font-bold">{label}</span>
        <span className="block truncate text-[13px] text-muted">{hint}</span>
      </span>
      <ChevronIcon size={18} className="shrink-0 text-muted" />
    </>
  );
  const cls = "flex min-h-[60px] w-full items-center gap-3 rounded-[14px] bg-surface px-4 py-2.5 text-left ring-1 ring-inset ring-card-line hover:ring-line";
  return href ? <Link href={href} className={cls}>{inner}</Link> : <button onClick={onClick} className={cls}>{inner}</button>;
}

/** Marks a standard size: furniture from the shelf is a stand-in, not something to buy. */
function StandardTag({ children }: { children: ReactNode }) {
  return (
    <span className="inline-flex h-6 shrink-0 items-center gap-1 rounded-full bg-sunken px-2 text-[11.5px] font-bold text-ink">
      <RulerIcon size={13} />{children}
    </span>
  );
}

/** Number field in cm. Empty or 0 reads as missing. */
function CmField({ id, label, value, onChange }: { id: string; label: string; value: string; onChange: (v: string) => void }) {
  return (
    <div>
      <label htmlFor={id} className="mb-1 block text-[13px] font-semibold">{label} (cm)</label>
      <input id={id} type="number" inputMode="decimal" min="1" max="2000" step="0.5" value={value} onChange={e => onChange(e.target.value)} className={`${field} num`} />
    </div>
  );
}
/** A piece at a new size, or in a room of a new size: it stays inside the room, and against the right or front
 *  wall if it stood there (like a door or a window in that wall). */
function resized<T extends { x: number; y: number; w: number; d: number }>(f: T, room: { w: number; d: number }, next: { w: number; d: number }, size: { w: number; d: number }): T {
  const w = Math.min(size.w, next.w), d = Math.min(size.d, next.d);
  const x = f.x + f.w >= room.w - 0.5 ? next.w - w : f.x, y = f.y + f.d >= room.d - 0.5 ? next.d - d : f.y;
  return { ...f, ...clampToRoom(next, { x, y, w, d }, 0) };
}

const cmOf = (v: string) => { const n = Number(v); return n > 0 && n <= 2000 ? Math.round(n * 2) / 2 : null; };

type Editing = { kind: "room" } | { kind: "gap" } | { kind: "furniture"; id: string } | null;
/** A shelf piece being dragged with the mouse: where the pointer is, and the piece where it would land (null off the plan). */
type Carry = { name: string; x: number; y: number; ghost: Furniture | null };

/** Room helper: rules, not GPT. Each product is checked against the gap with the backend's fit check. */
function RoomHelper({ room }: { room: Room }) {
  const { data, error, loading } = useApi<{ items: ProductCard[] }>("/api/products");
  const eligible = (data?.items ?? []).filter(p => p.has_3d && p.badge && p.badge !== "stated" && p.size_mm);
  const fits = useGapFits(room.gap ? eligible.map(p => ({ id: p.id, variantId: null, size: p.size_mm })) : null, room.gap);
  const placedIds = new Set(room.placed.map(p => p.productId));
  const good = eligible.filter(p => { const r = fits[fitId(p.id, null)]; return r && r !== "error" && r.fits === true && !placedIds.has(p.id); });
  const asked = eligible.every(p => fits[fitId(p.id, null)] !== undefined);
  const offline = !!error || (eligible.length > 0 && asked && eligible.every(p => fits[fitId(p.id, null)] === "error"));
  return (
    <section className={CARD} aria-labelledby="helper-title">
      <h2 id="helper-title" className="text-[17px] font-bold">Room helper</h2>
      {!room.gap ? (
        <p className="mt-1 text-sm text-muted">Add a gap, and the Room helper lists what in the shop fits it.</p>
      ) : offline ? (
        <p className="mt-2 rounded-xl bg-sunken px-3 py-2.5 text-sm">The Room helper is offline. You can still drag things around the plan.</p>
      ) : loading || !asked ? (
        <div className="mt-3 space-y-2"><div className="skeleton h-14 rounded-xl" /><div className="skeleton h-14 rounded-xl" /></div>
      ) : (
        <>
          <p className="mt-1 text-[13px] text-muted">What fits your {f1(room.gap.w)} gap, checked with the same fit maths as Will it fit?</p>
          {good.length === 0 ? (
            <p className="mt-3 text-sm text-muted">Nothing else in the shop fits this gap yet.</p>
          ) : (
            <ul className="mt-2 divide-y divide-rule">
              {good.slice(0, 4).map(p => {
                const w = Math.max(p.size_mm![0], p.size_mm![1]) / 10, d = Math.min(p.size_mm![0], p.size_mm![1]) / 10;
                return (
                  <li key={p.id} className="flex items-center gap-3 py-2.5">
                    <span className="grid h-12 w-12 shrink-0 place-items-center overflow-hidden rounded-[10px] bg-surface ring-1 ring-inset ring-card-line">
                      {/* eslint-disable-next-line @next/next/no-img-element */}
                      {p.cover_url ? <img src={p.cover_url} alt="" className="h-full w-full object-contain" /> : <CubeIcon size={22} />}
                    </span>
                    <span className="min-w-0 flex-1">
                      <span className="line-clamp-1 text-[13.5px] font-semibold">{p.title}</span>
                      <span className="num block text-[12.5px] text-muted">{rm(p.price)} · {p.badge === "verified" ? "Fits" : "Likely fits"}</span>
                    </span>
                    <button onClick={() => placeInRoom(room.id, { productId: p.id, variantId: null, title: p.title, cover: p.cover_url, badge: p.badge, w, d })}
                      className="h-11 shrink-0 rounded-[10px] bg-brand-soft px-3.5 text-[13.5px] font-bold text-brand-dark hover:brightness-95">Place</button>
                  </li>
                );
              })}
            </ul>
          )}
        </>
      )}
    </section>
  );
}

export default function RoomView() {
  const { id } = useParams<{ id: string }>();
  const pre = useSearchParams().get("item");
  const rooms = useRooms();
  const room = rooms?.rooms.find(r => r.id === id) ?? null;
  const [selected, setSelected] = useState<Target | null>(pre ? { type: "placed", id: pre } : null);
  const [preview, setPreview] = useState<Placed | null>(null);
  const [editing, setEditing] = useState<Editing>(null);
  const [form, setForm] = useState({ name: "", w: "", d: "" });
  const [note, setNote] = useState<string | null>(null);
  const [carry, setCarry] = useState<Carry | null>(null);
  // a product let go on something new, waiting for the buyer to say yes or no
  const [asking, setAsking] = useState<StackAsk | null>(null);
  const askButton = useRef<HTMLButtonElement>(null);
  const carryFrom = useRef<{ x: number; y: number; moved: boolean } | null>(null);
  const planBox = useRef<HTMLElement>(null);
  // each placed product seen from above, drawn from its own 3D model behind the plan
  const views = useTopViews(room?.placed ?? []);

  useEffect(() => {
    if (!note) return;
    const t = setTimeout(() => setNote(null), 2600);
    return () => clearTimeout(t);
  }, [note]);
  useEffect(() => { if (asking) askButton.current?.focus({ preventScroll: true }); }, [asking]);

  if (!rooms) return <div className="mx-auto max-w-6xl px-4 py-5"><div className="skeleton h-[70vh] rounded-2xl" /></div>;
  if (!room) {
    return (
      <div className="mx-auto max-w-md px-4 py-20 text-center">
        <h1 className="text-[22px] font-extrabold tracking-tight">This room is not here</h1>
        <p className="mt-2 text-sm text-muted">Rooms are kept in this browser. It may have been deleted, or saved on another device.</p>
        <Link href="/room" className="mt-5 inline-grid h-12 place-items-center rounded-xl bg-brand px-6 text-[15px] font-bold text-white">My rooms</Link>
      </div>
    );
  }

  const save = (r: Room) => updateRoom(r.id, () => settle(r));
  const picked = selected?.type === "placed" ? room.placed.find(p => p.id === selected.id) ?? null : null;
  const shownItem = preview ?? picked ?? room.placed[room.placed.length - 1] ?? null;
  const open = (e: Exclude<Editing, null>) => {
    if (e.kind === "room") setForm({ name: room.name, w: String(room.w), d: String(room.d) });
    if (e.kind === "gap") setForm({ name: room.gap?.name ?? "Gap", w: room.gap ? String(room.gap.w) : "", d: room.gap ? String(room.gap.d) : "" });
    if (e.kind === "furniture") {
      const f = room.furniture.find(x => x.id === e.id);
      if (f) setForm({ name: f.name, w: String(f.w), d: String(f.d) });
    }
    setEditing(e);
  };

  const turn = (p: Placed) => {
    const others = { ...room, placed: room.placed.filter(x => x.id !== p.id) };
    const cx = p.x + p.w / 2, cy = p.y + p.d / 2;
    let spot: Rect = clampToRoom(room, { x: cx - p.d / 2, y: cy - p.w / 2, w: p.d, d: p.w });
    if (hitBy(others, spot, undefined, p.on)) {
      if (p.on) { setNote(`There is no room to turn it on ${nameOf(room, p.on)}.`); return; }
      const free = findSpot(others, p.d, p.w);
      if (!free) { setNote("There is no free spot for it turned."); return; }
      spot = free;
    }
    save(turnWithStack(room, p.id, spot));
  };

  const toFloor = (p: Placed) => {
    const next = offToFloor(room, p.id);
    if (next) save(next); else setNote("There is no free spot on the floor for it.");
  };

  // the question only stands while the product is still in the room
  const askedItem = asking ? room.placed.find(p => p.id === asking.id) ?? null : null;
  const ask = askedItem ? asking : null;
  // yes: it goes on top where it was let go; no: back to the last spot that fitted
  const answer = (yes: boolean) => {
    if (!ask) return;
    const t: Target = { type: "placed", id: ask.id };
    save(yes ? moved(room, t, ask.at, ask.on) : moved(room, t, ask.back, ask.backOn));
    setAsking(null);
  };
  const planRoom = ask ? moved(room, { type: "placed", id: ask.id }, ask.at, ask.on) : room;
  const fresh = !!preview?.on && preview.on !== room.placed.find(p => p.id === preview.id)?.on;

  const label = `Room plan of the ${inSentence(room.name, "room")} seen from above, ${room.w} by ${room.d} cm. ` + (shownItem
    ? (() => { const v = verdict(room, shownItem); return v.kind === "blocked" ? `${shortName(shownItem.title)} is over ${v.by}, so it is greyed out. Drag it, or use the arrow keys, to move it.` : `${shortName(shownItem.title)} ${v.kind === "on" ? `sits on ${v.name}` : v.kind === "gap" ? "sits in the gap" : v.kind === "tight" ? "is too tight for the gap" : "is on open floor"}. Drag it, or use the arrow keys, to try another spot.`; })()
    : "No product placed yet.");

  const saveForm = () => {
    const w = cmOf(form.w), d = cmOf(form.d);
    if (!editing || !w || !d) { setNote("Type a width and a depth above 0."); return; }
    if (editing.kind === "room" && (w < 50 || d < 50)) { setNote("A room is at least 50 cm each way."); return; }
    if (editing.kind === "room") {
      const next = { ...room, name: form.name.trim() || room.name, w, d };
      // furniture and the gap fit in the new room; a product keeps its measured size, and says so if it no longer fits
      save({
        ...next, furniture: next.furniture.map(f => resized(f, room, next, f)), gap: next.gap ? resized(next.gap, room, next, next.gap) : null,
        placed: next.placed.map(p => ({ ...p, ...clampToRoom(next, p) })),
      });
    } else if (editing.kind === "gap") {
      const at = room.gap ? { x: room.gap.x, y: room.gap.y } : findSpot({ ...room, gap: null }, w, d) ?? { x: 0, y: 0 };
      save({ ...room, gap: { name: form.name.trim() || "Gap", ...clampToRoom(room, { x: at.x, y: at.y, w, d }, 0) } });
    } else if (editing.kind === "furniture") {
      const fid = editing.id;
      save({ ...room, furniture: room.furniture.map(f => (f.id === fid ? { ...resized(f, room, room, { w, d }), name: form.name.trim() || f.name } : f)) });
    }
    setEditing(null);
  };

  const addPiece = (f: Furniture) => {
    save({ ...room, furniture: [...room.furniture, f] });
    setSelected({ type: "furniture", id: f.id });
    setNote(`${f.name} added to the plan.`);
  };
  // a tap or click on the shelf: on the first free spot, with the plan brought into view on a phone
  const addFromShelf = (item: ShelfItem, size: ShelfSize) => {
    addPiece(shelfPiece(room, item, size));
    const box = planBox.current?.getBoundingClientRect();
    if (box && (box.top < 0 || box.top > innerHeight * 0.5)) planBox.current?.scrollIntoView({ behavior: "smooth", block: "start" });
  };
  // the plan point under the pointer, or null when the pointer is not over the room
  const overPlan = (e: PointerEvent): { x: number; y: number } | null => {
    const svg = planBox.current?.querySelector("svg"), m = svg?.getScreenCTM();
    if (!m) return null;
    const p = new DOMPoint(e.clientX, e.clientY).matrixTransform(m.inverse());
    return p.x > -15 && p.x < room.w + 15 && p.y > -15 && p.y < room.d + 15 ? { x: p.x, y: p.y } : null;
  };
  // dragging a shelf piece onto the plan with a mouse or pen
  const carryPiece = (phase: CarryPhase, item: ShelfItem, size: ShelfSize, e: PointerEvent) => {
    if (phase === "down") { carryFrom.current = { x: e.clientX, y: e.clientY, moved: false }; return; }
    const from = carryFrom.current;
    if (!from) return;
    if (phase === "move") {
      if (!from.moved && Math.hypot(e.clientX - from.x, e.clientY - from.y) < 6) return;
      from.moved = true;
      const at = overPlan(e);
      setCarry({ name: size.name, x: e.clientX, y: e.clientY, ghost: at ? { ...shelfPiece(room, item, size, at), id: "ghost" } : null });
      return;
    }
    carryFrom.current = null;
    setCarry(null);
    const at = phase === "up" && from.moved ? overPlan(e) : null;
    if (at) addPiece(shelfPiece(room, item, size, at));
    return from.moved;
  };

  const editingFurniture = editing?.kind === "furniture" ? room.furniture.find(f => f.id === editing.id) : null;
  const sizes = editingFurniture ? { f: editingFurniture, item: shelfItemOf(editingFurniture) } : null;
  // a window has one size to set, its length: w in the back or front wall, d in a side wall
  const windowSide = editingFurniture?.kind === "window" ? (editingFurniture.w >= editingFurniture.d ? "w" : "d") : null;
  const shelfGroup = /living|dining/i.test(room.name) ? "living" : "bedroom";

  return (
    <div className="mx-auto max-w-6xl px-4 py-4 md:py-5">
      <div className="flex items-center gap-2">
        <Link href="/room" aria-label="My rooms" className="-ml-2 grid h-11 w-11 shrink-0 place-items-center rounded-xl hover:bg-surface"><BackIcon size={22} /></Link>
        <div className="min-w-0 flex-1">
          <h1 className="truncate text-[22px] font-extrabold leading-tight tracking-tight">{room.name}</h1>
          <div className="flex flex-wrap items-center gap-x-2.5 gap-y-1">
            <p className="num text-[13px] text-muted">{(room.w / 100).toFixed(2)} × {(room.d / 100).toFixed(2)} m</p>
            {/* opening a room only shows it; the buyer chooses the room the shop checks */}
            {rooms.current?.id === room.id ? (
              <span className="inline-flex items-center gap-1 text-[12.5px] font-semibold text-ink"><BagIcon size={14} />Shopping with this room</span>
            ) : (
              <button onClick={() => { setActiveRoom(room.id); setNote(`The shop now checks ${room.name}.`); }}
                className="inline-flex h-8 items-center gap-1 rounded-full bg-sunken px-3 text-[12.5px] font-semibold text-ink hover:bg-line">
                <BagIcon size={14} />Shop with this
              </button>
            )}
          </div>
        </div>
        <button onClick={() => open({ kind: "room" })} aria-label="Edit room" className="grid h-11 w-11 shrink-0 place-items-center rounded-xl hover:bg-surface"><EditIcon size={20} /></button>
      </div>

      <div className="mt-3 grid gap-4 md:grid-cols-[minmax(0,1.3fr)_minmax(0,1fr)] md:items-start">
        <div className="space-y-3 md:sticky md:top-[88px]">
          <section ref={planBox} className={`${CARD} scroll-mt-20 p-3`} aria-label="Room plan">
            <p className="mb-1 px-1 text-[13px] font-semibold text-muted">
              <span className="md:hidden">Drag a product to try a spot. Hold furniture to move it.</span>
              <span className="max-md:hidden">Drag anything to move it. Rest the pointer on it to measure.</span>
            </p>
            <RoomPlan room={planRoom} selected={selected ?? (shownItem ? { type: "placed", id: shownItem.id } : null)} label={label}
              readOnly={!!ask} holder={ask?.on} views={views} ghost={carry?.ghost}
              onSelect={setSelected} onCommit={save} onPreview={setPreview} onAsk={setAsking} />
          </section>
          {ask && askedItem ? (
            <div role="alertdialog" aria-labelledby="stack-ask" aria-describedby="stack-ask-note" onKeyDown={e => { if (e.key === "Escape") answer(false); }}
              className="rounded-[14px] bg-surface px-4 py-3.5 ring-2 ring-inset ring-ink">
              <p id="stack-ask" className="text-[17px] font-bold leading-snug">Put {shortName(askedItem.title)} on {nameOf(room, ask.on)}?</p>
              <p id="stack-ask-note" className="mt-0.5 text-[13px] text-muted">It then moves with {nameOf(room, ask.on)}. Drag it off any time to put it back on the floor.</p>
              <div className="mt-3 flex gap-2">
                <button ref={askButton} onClick={() => answer(true)} className="h-11 flex-1 rounded-xl bg-brand text-[15px] font-bold text-white hover:bg-brand-dark">Put it on top</button>
                <button onClick={() => answer(false)} className={SMALL_BTN}>Cancel</button>
              </div>
            </div>
          ) : shownItem
            ? <PlanResult room={preview ? { ...room, placed: room.placed.map(p => (p.id === preview.id ? preview : p)) } : room} item={shownItem} fresh={fresh} />
            : <ActionRow icon={<CubeIcon size={18} />} label="Try a product here" hint="Open a product and tap Try it in my room" href="/" />}
        </div>

        <div className="space-y-3">
          {room.placed.length > 0 && (
            <section className={CARD} aria-labelledby="placed-title">
              <h2 id="placed-title" className="text-[17px] font-bold">In this room</h2>
              <p className="mt-0.5 text-[13px] text-muted">Drop a product on furniture or on another product to stack it.</p>
              <ul className="mt-2 divide-y divide-rule">
                {/* what sits on a product is listed under it, one step in, like layers */}
                {stackRows(room).map(({ p, depth }) => {
                  const v = verdict(room, p);
                  const on = shownItem?.id === p.id;
                  const word = v.kind === "blocked" ? `Hits ${v.by}` : v.kind === "on" ? `On ${v.name}` : v.kind === "tight" ? "Too tight for the gap"
                    : v.kind === "gap" ? (p.badge === "verified" ? "Fits the gap" : "Likely fits the gap") : "On open floor";
                  return (
                    <li key={p.id} className="flex gap-3 py-3" style={depth ? { paddingLeft: 6 + (depth - 1) * 22 } : undefined}>
                      {depth > 0 && <span aria-hidden="true" className="-mr-1.5 -mt-3 h-10 w-3 shrink-0 rounded-bl-md border-b-2 border-l-2 border-line" />}
                      <button onClick={() => setSelected({ type: "placed", id: p.id })} aria-pressed={on}
                        className={`grid h-14 w-14 shrink-0 place-items-center overflow-hidden rounded-[10px] bg-surface ring-inset ${on ? "ring-2 ring-ink" : "ring-1 ring-card-line"}`}>
                        {/* eslint-disable-next-line @next/next/no-img-element */}
                        {p.cover ? <img src={p.cover} alt={`Select ${shortName(p.title)}`} className="h-full w-full object-contain" /> : <CubeIcon size={24} />}
                      </button>
                      <div className="min-w-0 flex-1">
                        <p className="line-clamp-2 text-[13.5px] font-semibold leading-snug">{p.title}</p>
                        <p className="num text-[12.5px] text-muted">{f1(p.w)} × {f1(p.d)} · {word}</p>
                        <div className="mt-1.5 flex flex-wrap gap-2">
                          <button onClick={() => turn(p)} className={SMALL_BTN}><TurnIcon size={16} />Turn</button>
                          <Link href={`/product/${p.productId}${p.variantId ? `?colour=${p.variantId}` : ""}`} className={SMALL_BTN}>View</Link>
                          {p.on && <button onClick={() => toFloor(p)} className={SMALL_BTN}>Put on floor</button>}
                          <button onClick={() => { save({ ...room, placed: room.placed.filter(x => x.id !== p.id) }); setSelected(null); }}
                            className="h-11 px-2 text-[13.5px] font-semibold text-muted hover:text-ink">Remove</button>
                        </div>
                      </div>
                    </li>
                  );
                })}
              </ul>
            </section>
          )}

          <section className={CARD} aria-labelledby="furniture-title">
            <div className="flex flex-wrap items-center justify-between gap-x-2 gap-y-1">
              <h2 id="furniture-title" className="text-[17px] font-bold">Furniture</h2>
              <StandardTag>Standard sizes</StandardTag>
            </div>
            <p className="mb-3 mt-0.5 text-[13px] text-muted">
              Stand-ins to picture your room with, not products.{" "}
              <span className="md:hidden">Tap one to add it to the plan.</span>
              <span className="max-md:hidden">Drag one onto the plan, or click to add it.</span>
            </p>
            <FurnitureShelf key={shelfGroup} group={shelfGroup} onAdd={addFromShelf} onCarry={carryPiece} />
            <h3 className="mt-4 text-[14px] font-bold">In your room</h3>
            {room.furniture.length === 0
              ? <p className="mt-0.5 text-sm text-muted">Nothing yet. Add the bed and the wardrobe, so products cannot be placed on them.</p>
              : (
                <ul className="divide-y divide-rule">
                  {room.furniture.map(f => (
                    <li key={f.id}>
                      <button onClick={() => open({ kind: "furniture", id: f.id })} className="flex min-h-12 w-full items-center gap-2 py-2 text-left">
                        <span className="min-w-0 flex-1 truncate text-sm font-semibold">{f.name}</span>
                        {standardOf(f) && f.kind !== "door" && f.kind !== "window" && <StandardTag>Standard</StandardTag>}
                        <span className="num text-[13px] text-muted">{f.kind === "window" ? `${f1(Math.max(f.w, f.d))} wide` : `${f1(f.w)} × ${f1(f.d)}`}</span>
                        <ChevronIcon size={16} className="shrink-0 text-muted" />
                      </button>
                    </li>
                  ))}
                </ul>
              )}
          </section>

          {room.gap ? (
            <section className={CARD} aria-labelledby="gap-title">
              <div className="flex items-center justify-between gap-2">
                <h2 id="gap-title" className="text-[17px] font-bold">{room.gap.name}</h2>
                <button onClick={() => open({ kind: "gap" })} className="h-11 text-[13.5px] font-bold text-price">Edit</button>
              </div>
              <p className="num text-sm text-muted">{f1(room.gap.w)} wide · {f1(room.gap.d)} deep. The shop shows what fits it.</p>
            </section>
          ) : (
            <ActionRow icon={<RoomIcon size={18} />} label="Add a gap" hint="Then we'll check what fits" onClick={() => open({ kind: "gap" })} />
          )}

          <RoomHelper room={room} />

        </div>
      </div>

      <Sheet open={!!editing} onClose={() => setEditing(null)}
        title={editing?.kind === "room" ? "Edit room" : editing?.kind === "gap" ? (room.gap ? "Edit the gap" : "Add a gap") : editingFurniture?.name ?? "Furniture"}>
        <form onSubmit={e => { e.preventDefault(); saveForm(); }} className="space-y-3">
          {editing?.kind === "gap" && <p className="text-sm text-muted">The free space you want to fill, for example between the bed and the wall. Measure it with a tape.</p>}
          <div>
            <label htmlFor="ed-name" className="mb-1 block text-[13px] font-semibold">Name</label>
            <input id="ed-name" value={form.name} maxLength={40} onChange={e => setForm({ ...form, name: e.target.value })} className={field} />
          </div>
          {sizes?.item && sizes.item.sizes.length > 1 && (
            <div>
              <p className="mb-1 text-[13px] font-semibold">Standard sizes</p>
              <div className="flex flex-wrap gap-1.5">
                {sizes.item.sizes.map((z, j) => {
                  // keep the way the piece stands: its long side where it is now
                  const turned = (sizes.f.w >= sizes.f.d) !== (z.w >= z.d);
                  const w = String(turned ? z.d : z.w), d = String(turned ? z.w : z.d);
                  const on = form.w === w && form.d === d;
                  return (
                    <button key={j} type="button" aria-pressed={on}
                      onClick={() => setForm({ name: plainName(form.name) ? z.name : form.name, w, d })}
                      className={`num h-9 rounded-full px-3 text-[13px] font-semibold ring-1 ring-inset ${on ? "bg-ink text-white ring-ink" : "ring-line hover:ring-ink"}`}>
                      {z.label}
                    </button>
                  );
                })}
              </div>
            </div>
          )}
          {windowSide ? (
            <CmField id={`ed-${windowSide}`} label="Length" value={form[windowSide]} onChange={v => setForm({ ...form, [windowSide]: v })} />
          ) : (
            <div className="grid grid-cols-2 gap-2">
              <CmField id="ed-w" label="Width" value={form.w} onChange={v => setForm({ ...form, w: v })} />
              <CmField id="ed-d" label="Depth" value={form.d} onChange={v => setForm({ ...form, d: v })} />
            </div>
          )}
          <button type="submit" className="h-12 w-full rounded-xl bg-brand text-[15px] font-bold text-white hover:bg-brand-dark">Save</button>
          {editing?.kind === "furniture" && editingFurniture && (
            <div className={`grid gap-2 ${editingFurniture.kind === "window" ? "grid-cols-1" : "grid-cols-2"}`}>
              {/* a window stays in its wall, so it is not turned */}
              {editingFurniture.kind !== "window" && <button type="button" onClick={() => {
                const f = editingFurniture;
                save({ ...room, furniture: room.furniture.map(x => (x.id === f.id ? resized(f, room, room, { w: f.d, d: f.w }) : x)) });
                setEditing(null);
              }} className="h-11 rounded-xl text-sm font-semibold ring-1 ring-inset ring-line hover:ring-ink">Turn it</button>}
              <button type="button" onClick={() => { save({ ...room, furniture: room.furniture.filter(x => x.id !== editingFurniture.id) }); setEditing(null); }}
                className="h-11 rounded-xl text-sm font-semibold ring-1 ring-inset ring-line hover:ring-ink">Remove</button>
            </div>
          )}
          {editing?.kind === "gap" && room.gap && (
            <button type="button" onClick={() => { save({ ...room, gap: null }); setEditing(null); }}
              className="h-11 w-full rounded-xl text-sm font-semibold ring-1 ring-inset ring-line hover:ring-ink">Remove the gap</button>
          )}
        </form>
      </Sheet>


      {carry && !carry.ghost && (
        <span className="pointer-events-none fixed z-50 rounded-lg bg-ink px-2.5 py-1.5 text-[13px] font-semibold text-white shadow-float"
          style={{ left: carry.x + 14, top: carry.y + 14 }} aria-hidden="true">{carry.name}</span>
      )}

      <div aria-live="polite" className="pointer-events-none fixed inset-x-0 bottom-24 z-50 flex justify-center px-4 md:bottom-8">
        {note && <span className="sheet-panel rounded-xl bg-ink px-4 py-2.5 text-sm font-semibold text-white shadow-float">{note}</span>}
      </div>
    </div>
  );
}
