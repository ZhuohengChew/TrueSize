"use client";
import { useEffect, useId, useRef, useState, type KeyboardEvent, type PointerEvent } from "react";
import { byStack, clampToRoom, hitBy, landing, moveWithStack, rulersFor, type Rect, type Ruler } from "@/lib/plan";
import { plainName, type Furniture, type Kind, type Placed, type Room } from "@/lib/room";
import { topKey, type TopViews } from "@/lib/topView";

/** The room seen from above, in cm. Everything can be dragged: products right away; furniture and the gap with
 *  a mouse right away (a move arrow shows on hover) and on touch after a short hold, so a swipe never moves the
 *  bed by mistake. Products over furniture grey out and, when let go, go back to the last spot that fits.
 *  A product let go with its middle on something new (a lamp on a bedside table) is not put there yet: onAsk
 *  asks the buyer first. What sits on something is drawn above it and moves with it.
 *  Resting the mouse on something for a second, or dragging it, shows yellow tape rulers to its neighbours.
 *  A piece being dragged in from the furniture shelf (ghost) shows where it would land, with its rulers.
 *  Illustration colours (wood floor, bed, wardrobe) are fixed here; the UI colours come from the theme. */

export type Target = { type: "placed" | "furniture" | "gap"; id: string };
type Pt = { x: number; y: number };
/** A product let go on something new: put it `on` that at `at`, or send it back to `back` on `backOn`. */
export type StackAsk = { id: string; at: Pt; on: string; back: Pt; backOn?: string };
/** on: what a dragged product would sit on where it is now; ask: true when that is something new. */
type Drag = Target & { ox: number; oy: number; pos: Pt; on?: string; ask: boolean; lastOk: Pt; lastOn?: string; moved: boolean };
type Hold = { t: Target; at: Pt; sx: number; sy: number; timer: ReturnType<typeof setTimeout> };

const C = {
  floor: "#EBD8B8", floorLine: "#DEC69F", wall: "#3D3833", bedFrame: "#B98A5B", sheet: "#FBF7F0", duvet: "#EFE4D3",
  throwFill: "#D4A48C", wardrobe: "#C69A6B", wardrobeTop: "#D3AC80", wardrobeDoor: "#A87A4D", desk: "#D9C3A0",
  sofa: "#B9C6B2", sofaDark: "#9FB097", chair: "#CDB48F", chairDark: "#B39A74", plant: "#8FAE84",
  other: "#D6D2C6", item: "#E7C295", itemLine: "#BC8A56", blocked: "#D9D6D0", blockedLine: "#8C8F98",
};

const HOVER_MS = 1000;  // rest the mouse this long to see the rulers
const HOLD_MS = 350;    // touch: hold furniture this long to pick it up

const half = (v: number) => Math.round(v * 2) / 2;
const same = (a: Target | null, b: Target | null) => a?.type === b?.type && a?.id === b?.id;

function rectOf(room: Room, t: Target): Rect | null {
  if (t.type === "gap") return room.gap;
  if (t.type === "furniture") return room.furniture.find(f => f.id === t.id) ?? null;
  return room.placed.find(p => p.id === t.id) ?? null;
}

/** The room with one thing moved to (x, y), and what sits on it moved along. A product then sits on `on`
 *  (none: the floor). */
export function moved(room: Room, t: Target, at: Pt, on?: string): Room {
  if (t.type === "gap") return room.gap ? { ...room, gap: { ...room.gap, ...at } } : room;
  return moveWithStack(room, t.id, at, on);
}

const near = (r: Rect, p: Pt, pad: number) => p.x >= r.x - pad && p.x <= r.x + r.w + pad && p.y >= r.y - pad && p.y <= r.y + r.d + pad;

export default function RoomPlan({ room, selected, readOnly = false, views, ghost, holder, onSelect, onCommit, onPreview, onAsk, label }: {
  room: Room; selected?: Target | null; readOnly?: boolean;
  /** a shelf piece on its way in: drawn faintly where it would land */
  ghost?: Furniture | null;
  /** pictures of the placed products from above; without one a product is a plain box */
  views?: TopViews;
  /** the id of something a product is about to be put on: outlined */
  holder?: string | null;
  onSelect?: (t: Target | null) => void; onCommit?: (room: Room) => void; onPreview?: (p: Placed | null) => void;
  /** a product let go on something new; without it, the product goes back to the last spot that fits */
  onAsk?: (a: StackAsk) => void;
  /** what a screen reader hears for the plan */
  label: string;
}) {
  const svg = useRef<SVGSVGElement>(null);
  const lift = `lift${useId().replace(/:/g, "")}`;  // the soft shadow under product pictures
  const [drag, setDrag] = useState<Drag | null>(null);
  const [hover, setHover] = useState<Target | null>(null);    // under the mouse now: the move hint
  const [measure, setMeasure] = useState<Target | null>(null); // under the mouse for a second: the rulers
  const [tapped, setTapped] = useState<Target | null>(null);   // touch has no hover: a tap shows the rulers
  const hoverTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const hold = useRef<Hold | null>(null);
  const [ppu, setPpu] = useState(2);  // screen pixels per cm, so labels keep one size on any screen
  const dragged = drag ? moved(room, drag, drag.pos, drag.type === "placed" ? drag.on : undefined) : room;
  const holderId = drag?.ask ? drag.on : holder;
  const shown = ghost ? { ...dragged, furniture: [...dragged.furniture, ghost] } : dragged;
  const touchPad = Math.max(6, Math.min(room.w, room.d) * 0.03);  // small items stay easy to grab with a finger

  useEffect(() => () => {
    if (hoverTimer.current) clearTimeout(hoverTimer.current);
    if (hold.current) clearTimeout(hold.current.timer);
  }, []);
  useEffect(() => {
    const s = svg.current;
    if (!s || readOnly) return;
    const ro = new ResizeObserver(() => setPpu(s.clientWidth / (room.w + 60) || 2));
    ro.observe(s);
    return () => ro.disconnect();
  }, [room.w, readOnly]);

  const toPlan = (e: PointerEvent): Pt | null => {
    const s = svg.current, m = s?.getScreenCTM();
    if (!s || !m) return null;
    const pt = s.createSVGPoint();
    pt.x = e.clientX; pt.y = e.clientY;
    const p = pt.matrixTransform(m.inverse());
    return { x: p.x, y: p.y };
  };

  // a product right under the pointer first (the top of a stack first); then the gap's edge, which grabs the gap
  // even with a product in it; then a product within finger reach, the rest of the gap, and furniture
  const pick = (p: Pt, pad: number): Target | null => {
    const placed = byStack(room).reverse();
    for (const it of placed) if (near(it, p, 0)) return { type: "placed", id: it.id };
    const g = room.gap, edge = Math.max(3, 8 / ppu);
    // the band runs just inside the gap, so it never takes the edge of the bed beside it
    if (g && near(g, p, 0) && !near({ x: g.x + edge, y: g.y + edge, w: g.w - 2 * edge, d: g.d - 2 * edge }, p, 0)) return { type: "gap", id: "gap" };
    for (const it of placed) if (near(it, p, pad)) return { type: "placed", id: it.id };
    if (room.gap && near(room.gap, p, 0)) return { type: "gap", id: "gap" };
    // windows stay in their wall; they are changed from the furniture list
    for (const f of [...room.furniture].reverse()) if (f.kind !== "window" && near(f, p, 0)) return { type: "furniture", id: f.id };
    return null;
  };

  const startDrag = (t: Target, p: Pt) => {
    const r = rectOf(room, t);
    if (!r) return;
    const on = t.type === "placed" ? (r as Placed).on : undefined;
    setDrag({ ...t, ox: p.x - r.x, oy: p.y - r.y, pos: { x: r.x, y: r.y }, on, ask: false, lastOk: { x: r.x, y: r.y }, lastOn: on, moved: false });
  };

  const clearHover = () => {
    if (hoverTimer.current) clearTimeout(hoverTimer.current);
    hoverTimer.current = null;
    setHover(null); setMeasure(null);
  };

  const down = (e: PointerEvent<SVGSVGElement>) => {
    if (readOnly) return;
    const p = toPlan(e);
    if (!p) return;
    const mouse = e.pointerType === "mouse";
    const t = pick(p, mouse ? 0 : touchPad);
    onSelect?.(t);
    if (!mouse) setTapped(t);
    if (!t) return;
    try { e.currentTarget.setPointerCapture(e.pointerId); } catch {}
    if (mouse || t.type === "placed") { startDrag(t, p); return; }
    // touch on furniture or the gap: pick it up only after a short hold
    if (hold.current) clearTimeout(hold.current.timer);
    hold.current = { t, at: p, sx: e.clientX, sy: e.clientY, timer: setTimeout(() => { startDrag(t, p); hold.current = null; }, HOLD_MS) };
  };

  const move = (e: PointerEvent<SVGSVGElement>) => {
    const p = toPlan(e);
    if (!p) return;
    if (hold.current && Math.hypot(e.clientX - hold.current.sx, e.clientY - hold.current.sy) > 8) {
      clearTimeout(hold.current.timer); hold.current = null;  // a swipe, not a hold
    }
    if (!drag) {
      if (readOnly || e.pointerType !== "mouse") return;
      const t = pick(p, 0);
      if (!same(t, hover)) {
        if (hoverTimer.current) clearTimeout(hoverTimer.current);
        setHover(t); setMeasure(null);
        hoverTimer.current = t ? setTimeout(() => setMeasure(t), HOVER_MS) : null;
      }
      return;
    }
    const r = rectOf(room, drag);
    if (!r) return;
    const c = clampToRoom(room, { ...r, x: half(p.x - drag.ox), y: half(p.y - drag.oy) }, drag.type === "placed" ? undefined : 0);
    const pos = { x: c.x, y: c.y };
    if (drag.type !== "placed") { setDrag({ ...drag, pos, moved: true }); return; }
    const item = { ...(r as Placed), ...pos };
    const land = landing(room, item);
    const fits = land.kind === "fits";
    onPreview?.({ ...item, on: land.on });
    setDrag({ ...drag, pos, on: land.on, ask: land.kind === "ask", lastOk: fits ? pos : drag.lastOk, lastOn: fits ? land.on : drag.lastOn, moved: true });
  };

  const up = () => {
    if (hold.current) { clearTimeout(hold.current.timer); hold.current = null; }
    if (!drag) return;
    const r = rectOf(room, drag);
    setDrag(null);
    onPreview?.(null);
    if (!drag.moved || !r) return;
    if (drag.type !== "placed") { onCommit?.(moved(room, drag, drag.pos)); return; }
    const land = landing(room, { ...(r as Placed), ...drag.pos });
    if (land.kind === "ask" && onAsk) { onAsk({ id: drag.id, at: drag.pos, on: land.on, back: drag.lastOk, backOn: drag.lastOn }); return; }
    // blocked, or nobody to ask: back to the last spot that fits
    onCommit?.(land.kind === "fits" ? moved(room, drag, drag.pos, land.on) : moved(room, drag, drag.lastOk, drag.lastOn));
  };

  // keyboard: arrows nudge the selected thing by 1 cm (Shift: 10 cm); a product never goes into a spot that does
  // not fit, and asks before it goes on something new
  const key = (e: KeyboardEvent<SVGSVGElement>) => {
    if (readOnly || !selected) return;
    const step = e.shiftKey ? 10 : 1;
    const d = { ArrowLeft: [-step, 0], ArrowRight: [step, 0], ArrowUp: [0, -step], ArrowDown: [0, step] }[e.key];
    const r = rectOf(room, selected);
    if (!d || !r) return;
    if (selected.type === "furniture" && room.furniture.find(f => f.id === selected.id)?.kind === "window") return;  // stays in its wall
    e.preventDefault();
    const c = clampToRoom(room, { ...r, x: r.x + d[0], y: r.y + d[1] }, selected.type === "placed" ? undefined : 0);
    const at = { x: c.x, y: c.y };
    if (selected.type !== "placed") { onCommit?.(moved(room, selected, at)); return; }
    const p = r as Placed, land = landing(room, { ...p, ...at });
    if (land.kind === "ask" && onAsk) { onAsk({ id: p.id, at, on: land.on, back: { x: p.x, y: p.y }, backOn: p.on }); return; }
    // never into a spot that does not fit, but always out of one
    if (land.kind !== "fits" && !hitBy(room, p, p.id, p.on)) return;
    onCommit?.(moved(room, selected, at, land.kind === "fits" ? land.on : p.on));
  };

  const W = room.w, D = room.d;
  const label10 = Math.max(10, Math.min(W, D) * 0.04);
  // the rulers follow what is dragged in or around, or what the mouse has rested on
  const ruled: Target | null = ghost ? { type: "furniture", id: ghost.id } : drag ?? measure ?? tapped;
  const rulers = ruled ? rulersFor(shown, ruled) : [];
  const hint = !drag && hover && hover.type !== "placed" ? rectOf(shown, hover) : null;
  const cursor = drag ? "cursor-grabbing" : readOnly ? "" : hover?.type === "placed" ? "cursor-grab" : hover ? "cursor-move" : "";
  return (
    <svg
      ref={svg} viewBox={`-30 -34 ${W + 60} ${D + 64}`} role="img" aria-label={label}
      tabIndex={readOnly ? -1 : 0} onKeyDown={key}
      onPointerDown={down} onPointerMove={move} onPointerUp={up} onPointerCancel={up} onPointerLeave={clearHover}
      className={`block w-full select-none outline-none focus-visible:outline-2 focus-visible:outline-ink ${readOnly ? "" : "touch-none"} ${cursor}`}
      style={{ fontFamily: "var(--font-sans)" }}
    >
      <defs>
        <filter id={lift} x="-20%" y="-20%" width="140%" height="140%">
          <feDropShadow dx="0" dy="1.5" stdDeviation="1.6" floodColor="#3D2A17" floodOpacity="0.45" />
        </filter>
      </defs>
      <rect x={0} y={0} width={W} height={D} fill={C.floor} />
      <g stroke={C.floorLine} strokeWidth={1}>
        {Array.from({ length: Math.floor(W / 20) }, (_, i) => <line key={i} x1={(i + 1) * 20} y1={0} x2={(i + 1) * 20} y2={D} />)}
      </g>
      {shown.furniture.map(f => (
        <g key={f.id} opacity={f.id === ghost?.id ? 0.7 : undefined}>
          <Piece f={f} room={room} on={selected?.type === "furniture" && selected.id === f.id}
            hot={f.id === ghost?.id || f.id === holderId || (hover?.type === "furniture" && hover.id === f.id) || (drag?.type === "furniture" && drag.id === f.id)} />
        </g>
      ))}
      <rect x={-2} y={-2} width={W + 4} height={D + 4} fill="none" stroke={C.wall} strokeWidth={4} />
      {shown.furniture.filter(f => f.kind === "door" && f.y + f.d >= D - 1).map(f => (
        <line key={`gap-${f.id}`} x1={f.x} y1={D + 0.5} x2={f.x + f.w} y2={D + 0.5} stroke={C.floor} strokeWidth={6} />
      ))}
      {shown.furniture.filter(f => f.kind === "window").map(f => <WindowMark key={f.id} f={f} room={room} on={f.id === ghost?.id || (selected?.type === "furniture" && selected.id === f.id)} />)}
      {shown.gap && <GapMark g={shown.gap} on={selected?.type === "gap" || hover?.type === "gap" || drag?.type === "gap"} />}
      {byStack(shown).map(p => {
        const blocked = !!hitBy(dragged, p, p.id, p.on);  // a shelf piece on its way in is not there yet
        const on = selected?.type === "placed" && selected.id === p.id;
        const holds = p.id === holderId;
        const v = views?.[topKey(p)];
        const pic = v && v !== "failed" ? v : null;
        // the picture's long side follows the item's long side; square-ish ones are drawn as they come
        const sq = (a: number) => Math.abs(Math.log(a)) < 0.1;
        const turn = !!pic && !sq(pic.ar) && !sq(p.w / p.d) && (pic.ar > 1) !== (p.w > p.d);
        const line = blocked ? C.blockedLine : "var(--color-ok)";
        return (
          <g key={p.id} transform={`translate(${p.x} ${p.y})`} opacity={blocked ? 0.6 : 1}>
            {holds
              ? <rect x={-4} y={-4} width={p.w + 8} height={p.d + 8} rx={4} fill="none" stroke="var(--color-ink)" strokeWidth={1.5} strokeDasharray="5 4" />
              : <rect x={-4} y={-4} width={p.w + 8} height={p.d + 8} rx={4} fill="none" stroke={line} strokeWidth={on ? 4 : 2.5} opacity={on ? 0.45 : 0.25} />}
            {pic ? (
              <>
                <g style={blocked ? { filter: "grayscale(1)" } : undefined}>
                  <image href={pic.src} preserveAspectRatio="none" filter={`url(#${lift})`}
                    {...(turn
                      ? { x: (p.w - p.d) / 2, y: (p.d - p.w) / 2, width: p.d, height: p.w, transform: `rotate(90 ${p.w / 2} ${p.d / 2})` }
                      : { x: 0, y: 0, width: p.w, height: p.d })} />
                </g>
                <rect x={0} y={0} width={p.w} height={p.d} rx={2} fill="none" stroke={line} strokeWidth={1.2}
                  strokeDasharray={blocked ? "4 3" : "3 3"} opacity={blocked ? 1 : 0.7} />
              </>
            ) : (
              <>
                <rect x={0} y={0} width={p.w} height={p.d} rx={2} fill={blocked ? C.blocked : C.item}
                  stroke={line} strokeWidth={1.6} strokeDasharray={blocked ? "4 3" : undefined} />
                {p.w > 10 && p.d > 10 && <rect x={3} y={3} width={p.w - 6} height={p.d - 6} rx={1.5} fill="none" stroke={blocked ? C.blocked : C.itemLine} strokeWidth={0.8} />}
              </>
            )}
          </g>
        );
      })}
      {hint && <MoveHint r={hint} ppu={ppu} />}
      {rulers.length > 0 && <Rulers rulers={rulers} ppu={ppu} />}
      <text x={W / 2} y={-14} textAnchor="middle" fontSize={label10} fontWeight={600} fill="var(--color-muted)">{(W / 100).toFixed(2)} m</text>
      <text x={-14} y={D / 2} textAnchor="middle" fontSize={label10} fontWeight={600} fill="var(--color-muted)" transform={`rotate(-90 -14 ${D / 2})`}>{(D / 100).toFixed(2)} m</text>
    </svg>
  );
}

/** A round move badge inside the top right corner of furniture or the gap under the mouse: it can be dragged.
 *  Inside, so pointing at it never leaves the piece. */
function MoveHint({ r, ppu }: { r: Rect; ppu: number }) {
  const rad = Math.min(13 / ppu, r.w / 2, r.d / 2), cx = r.x + r.w - Math.min(rad + 2, r.w / 2), cy = r.y + Math.min(rad + 2, r.d / 2);
  const s = (rad * 1.3) / 24;
  return (
    <g pointerEvents="none" aria-hidden="true">
      <circle cx={cx} cy={cy} r={rad} fill="var(--color-ink)" stroke="#fff" strokeWidth={1.5 / ppu} />
      <path transform={`translate(${cx - 12 * s} ${cy - 12 * s}) scale(${s})`} d="M12 3v18M3 12h18M12 3 9 6M12 3l3 3M12 21l-3-3M12 21l3-3M3 12l3-3M3 12l3 3M21 12l-3-3M21 12l-3 3"
        fill="none" stroke="#fff" strokeWidth={2.2} strokeLinecap="round" strokeLinejoin="round" />
    </g>
  );
}

/** Yellow tape from a thing to its neighbours, with the distance on a small yellow tag, like a tape measure.
 *  Sizes are in screen pixels, so the tags read the same on a phone and a laptop. */
function Rulers({ rulers, ppu }: { rulers: Ruler[]; ppu: number }) {
  const tape = 4 / ppu, fs = 12 / ppu, hair = 1 / ppu;
  return (
    <g pointerEvents="none">
      {rulers.map((r, i) => {
        const level = r.y1 === r.y2;
        const mx = (r.x1 + r.x2) / 2, my = (r.y1 + r.y2) / 2;
        const text = `${Number.isInteger(r.cm) ? r.cm : r.cm.toFixed(1)} cm`;
        const lw = text.length * fs * 0.58 + fs * 0.9, lh = fs * 1.55;
        const end = tape * 1.5;
        return (
          <g key={i}>
            <line x1={r.x1} y1={r.y1} x2={r.x2} y2={r.y2} stroke="var(--color-tape)" strokeWidth={tape} />
            {level ? (
              <path d={`M${r.x1} ${r.y1 - end}v${end * 2}M${r.x2} ${r.y2 - end}v${end * 2}`} stroke="var(--color-ink)" strokeWidth={1.5 * hair} />
            ) : (
              <path d={`M${r.x1 - end} ${r.y1}h${end * 2}M${r.x2 - end} ${r.y2}h${end * 2}`} stroke="var(--color-ink)" strokeWidth={1.5 * hair} />
            )}
            <rect x={mx - lw / 2} y={my - lh / 2} width={lw} height={lh} rx={3 * hair} fill="var(--color-tape)" stroke="var(--color-ink)" strokeWidth={hair} />
            <text x={mx} y={my + fs * 0.36} textAnchor="middle" fontSize={fs} fontWeight={600} fill="var(--color-ink)">{text}</text>
          </g>
        );
      })}
    </g>
  );
}

/** Draws a piece in its own frame: u runs from its front (u = 0) to its back against the wall (u = a), v along
 *  its length (0 to b). The back is the long side nearest a wall. */
function inFrame(f: Furniture, room: Room) {
  const tall = f.d >= f.w;
  const a = tall ? f.w : f.d, b = tall ? f.d : f.w;
  // SVG matrix(a b c d e f) maps (u, v) to (a·u + c·v + e, b·u + d·v + f)
  const transform = tall
    ? room.w - f.x - f.w <= f.x
      ? `matrix(1 0 0 1 ${f.x} ${f.y})`              // back on the right wall: front faces left
      : `matrix(-1 0 0 1 ${f.x + f.w} ${f.y})`       // back on the left wall: front faces right
    : f.y <= room.d - f.y - f.d
      ? `matrix(0 -1 1 0 ${f.x} ${f.y + f.d})`       // back on the top wall: front faces down
      : `matrix(0 1 1 0 ${f.x} ${f.y})`;             // back on the bottom wall: front faces up
  return { a, b, transform };
}

/** The piece's own name, on a small label, when the buyer gave it one (the drawing already says "wardrobe"). */
function NameTag({ f, room }: { f: Furniture; room: Room }) {
  if (plainName(f.name) || f.w < 30 || f.d < 20) return null;
  const fs = Math.max(9, Math.min(12, room.w * 0.035)), w = Math.min(f.w - 6, f.name.length * fs * 0.6 + fs);
  return (
    <g pointerEvents="none">
      <rect x={f.x + f.w / 2 - w / 2} y={f.y + f.d / 2 - fs * 0.85} width={w} height={fs * 1.7} rx={fs * 0.5} fill="rgba(255,255,255,0.85)" />
      <text x={f.x + f.w / 2} y={f.y + f.d / 2 + fs * 0.35} textAnchor="middle" fontSize={fs} fontWeight={600} fill="var(--color-ink)">
        {f.name.length * fs * 0.6 + fs > f.w - 6 ? `${f.name.slice(0, Math.max(3, Math.floor((f.w - 6 - fs) / (fs * 0.6)) - 1))}…` : f.name}
      </text>
    </g>
  );
}

/** A window, drawn in the wall it is nearest: a light opening with a line for the glass. */
function WindowMark({ f, room, on }: { f: Furniture; room: Room; on: boolean }) {
  const W = room.w, D = room.d, t = 4;
  const gaps = { top: f.y, bottom: D - f.y - f.d, left: f.x, right: W - f.x - f.w };
  const side = (Object.keys(gaps) as (keyof typeof gaps)[]).reduce((a, b) => (gaps[b] < gaps[a] ? b : a));
  const level = side === "top" || side === "bottom";
  // never longer than its wall
  const x0 = Math.max(0, f.x), y0 = Math.max(0, f.y);
  const x = level ? x0 : side === "left" ? -t : W, y = level ? (side === "top" ? -t : D) : y0;
  const w = level ? Math.min(W, f.x + f.w) - x0 : t, h = level ? t : Math.min(D, f.y + f.d) - y0;
  if (w <= 0 || h <= 0) return null;
  return (
    <g pointerEvents="none">
      <rect x={x} y={y} width={w} height={h} fill="#F7FBFD" stroke={on ? "var(--color-ink)" : C.wall} strokeWidth={on ? 1.2 : 0.8} />
      {level
        ? <line x1={x} y1={y + t / 2} x2={x + w} y2={y + t / 2} stroke="#7FA9C4" strokeWidth={1.2} />
        : <line x1={x + t / 2} y1={y} x2={x + t / 2} y2={y + h} stroke="#7FA9C4" strokeWidth={1.2} />}
    </g>
  );
}

function Piece({ f, room, on, hot }: { f: Furniture; room: Room; on: boolean; hot: boolean }) {
  if (f.kind === "window") return null;  // drawn in the wall, after it
  const outline = on || hot ? { stroke: "var(--color-ink)", strokeWidth: on ? 2 : 1.5, strokeDasharray: on ? undefined : "5 4" } : {};
  const box = (on || hot) && <rect x={f.x} y={f.y} width={f.w} height={f.d} rx={3} fill="none" {...outline} />;
  if (f.kind === "door") {
    // hinge at the bottom left of the box, the leaf swings into the room
    return (
      <g>
        <path d={`M ${f.x} ${f.y + f.d} L ${f.x} ${f.y} A ${f.w} ${f.d} 0 0 1 ${f.x + f.w} ${f.y + f.d} Z`} fill="rgba(61,56,51,0.06)" stroke={C.wall} strokeWidth={1.2} strokeDasharray="4 3" />
        <line x1={f.x} y1={f.y + f.d} x2={f.x} y2={f.y} stroke={C.wall} strokeWidth={2.5} />
        {box}
      </g>
    );
  }
  if (f.kind === "bed" && f.w >= 40 && f.d >= 40) {
    const tall = f.d >= f.w;  // pillows sit on the short side nearest the wall
    const pw = tall ? (f.w - 28) / 2 : 30, ph = tall ? 30 : (f.d - 28) / 2;
    return (
      <g>
        <rect x={f.x} y={f.y} width={f.w} height={f.d} rx={4} fill={C.bedFrame} />
        <rect x={f.x + 4} y={f.y + 8} width={f.w - 8} height={f.d - 12} rx={4} fill={C.sheet} />
        {tall ? (
          <>
            <rect x={f.x + 11} y={f.y + 16} width={pw} height={ph} rx={9} fill="#fff" stroke="var(--color-line)" strokeWidth={1.2} />
            <rect x={f.x + 17 + pw} y={f.y + 16} width={pw} height={ph} rx={9} fill="#fff" stroke="var(--color-line)" strokeWidth={1.2} />
            <rect x={f.x + 4} y={f.y + f.d * 0.29} width={f.w - 8} height={f.d * 0.69 - 4} rx={4} fill={C.duvet} />
            <rect x={f.x + 4} y={f.y + f.d * 0.8} width={f.w - 8} height={f.d * 0.13} fill={C.throwFill} />
          </>
        ) : (
          <>
            <rect x={f.x + 16} y={f.y + 11} width={pw} height={ph} rx={9} fill="#fff" stroke="var(--color-line)" strokeWidth={1.2} />
            <rect x={f.x + 16} y={f.y + 17 + ph} width={pw} height={ph} rx={9} fill="#fff" stroke="var(--color-line)" strokeWidth={1.2} />
            <rect x={f.x + f.w * 0.29} y={f.y + 4} width={f.w * 0.69 - 4} height={f.d - 8} rx={4} fill={C.duvet} />
          </>
        )}
        {box}
      </g>
    );
  }
  if (f.kind === "plant") {
    const r = Math.min(f.w, f.d) / 2;
    return (
      <g>
        <circle cx={f.x + f.w / 2} cy={f.y + f.d / 2} r={r} fill={C.plant} />
        <circle cx={f.x + f.w / 2} cy={f.y + f.d / 2} r={r * 0.45} fill="#6F9064" />
        {box}
      </g>
    );
  }
  if (f.kind === "wardrobe" && f.w >= 20 && f.d >= 20) {
    // from above: the top, doors along the front with handles, and clothes on a rail inside
    const { a, b, transform } = inFrame(f, room);
    const doors = Math.max(1, Math.round(b / 50)), dw = b / doors, band = Math.min(5, a * 0.1);
    const hangers = Math.max(3, Math.floor((b - 12) / 7));
    return (
      <g>
        <g transform={transform}>
          <rect x={0} y={0} width={a} height={b} rx={2} fill={C.wardrobe} />
          <rect x={band + 2} y={3} width={a - band - 5} height={b - 6} rx={1.5} fill={C.wardrobeTop} />
          <g stroke="rgba(61,40,20,0.28)" strokeWidth={1} strokeLinecap="round">
            {Array.from({ length: hangers }, (_, i) => {
              const v = 6 + (i + 0.5) * ((b - 12) / hangers);
              return <line key={i} x1={band + a * 0.16} y1={v} x2={a - a * 0.12} y2={v} />;
            })}
          </g>
          <line x1={band + (a - band) / 2} y1={6} x2={band + (a - band) / 2} y2={b - 6} stroke="rgba(61,40,20,0.45)" strokeWidth={1.4} />
          <rect x={0} y={0} width={band} height={b} fill={C.wardrobeDoor} />
          {Array.from({ length: doors - 1 }, (_, i) => (
            <line key={i} x1={0} y1={(i + 1) * dw} x2={band} y2={(i + 1) * dw} stroke="rgba(255,255,255,0.55)" strokeWidth={1} />
          ))}
          {Array.from({ length: doors }, (_, i) => (
            <circle key={i} cx={-1.2} cy={i * dw + (i % 2 === 0 ? dw - 6 : 6)} r={1.6} fill={C.wall} />
          ))}
        </g>
        <NameTag f={f} room={room} />
        {box}
      </g>
    );
  }
  if ((f.kind === "sofa" || f.kind === "chair") && f.w >= 20 && f.d >= 20) {
    // from above: back cushion against the wall, arms at the ends, seat cushions in front
    const { a, b, transform } = inFrame(f, room);
    const sofa = f.kind === "sofa";
    const back = a * 0.26, arm = sofa ? Math.min(b * 0.1, 16) : b * 0.12;
    const seats = sofa ? Math.max(1, Math.round((b - 2 * arm) / 60)) : 1, sw = (b - 2 * arm) / seats;
    const fill = sofa ? C.sofa : C.chair, dark = sofa ? C.sofaDark : C.chairDark;
    return (
      <g>
        <g transform={transform}>
          <rect x={0} y={0} width={a} height={b} rx={5} fill={dark} />
          <rect x={a - back} y={arm * 0.4} width={back - 2} height={b - arm * 0.8} rx={4} fill={fill} />
          {Array.from({ length: seats }, (_, i) => (
            <rect key={i} x={2} y={arm + i * sw + 1} width={a - back - 3} height={sw - 2} rx={4} fill={fill} />
          ))}
        </g>
        <NameTag f={f} room={room} />
        {box}
      </g>
    );
  }
  if (f.kind === "cabinet" && f.w >= 20 && f.d >= 15) {
    // from above: the top, with doors along the front
    const { a, b, transform } = inFrame(f, room);
    const doors = Math.max(1, Math.round(b / 40)), dw = b / doors, band = Math.min(4, a * 0.12);
    return (
      <g>
        <g transform={transform}>
          <rect x={0} y={0} width={a} height={b} rx={2} fill={C.wardrobe} />
          <rect x={band + 2} y={2.5} width={a - band - 4.5} height={b - 5} rx={1.5} fill={C.wardrobeTop} />
          <rect x={0} y={0} width={band} height={b} fill={C.wardrobeDoor} />
          {Array.from({ length: doors - 1 }, (_, i) => (
            <line key={i} x1={0} y1={(i + 1) * dw} x2={band} y2={(i + 1) * dw} stroke="rgba(255,255,255,0.55)" strokeWidth={1} />
          ))}
        </g>
        <NameTag f={f} room={room} />
        {box}
      </g>
    );
  }
  const fill = f.kind === "desk" || f.kind === "table" ? C.desk : f.kind === "wardrobe" ? C.wardrobe : C.other;
  const fs = Math.max(9, Math.min(13, Math.min(f.w, f.d) / 4, room.w * 0.04));
  const fits = f.name.length * fs * 0.58 <= f.w - 8;  // the name only when it fits inside
  return (
    <g>
      <rect x={f.x} y={f.y} width={f.w} height={f.d} rx={3} fill={fill} {...outline} />
      {f.w > 12 && f.d > 12 && <rect x={f.x + 4} y={f.y + 4} width={f.w - 8} height={f.d - 8} rx={2} fill="none" stroke="rgba(0,0,0,0.12)" strokeWidth={1} />}
      {fits && f.d >= 24 && (
        <text x={f.x + f.w / 2} y={f.y + f.d / 2 + fs / 3} textAnchor="middle" fontSize={fs} fontWeight={600} fill="rgba(31,36,51,0.7)">{f.name}</text>
      )}
    </g>
  );
}

/** A shelf picture: one piece drawn the way the plan draws it, filling a box about 2.3 times as wide as it is
 *  tall, at least 70 cm deep so small pieces still look small. A window is a piece of wall with the glass in it. */
export function PieceIcon({ kind, w, d }: { kind: Kind; w: number; d: number }) {
  if (kind === "window") {
    return (
      <svg viewBox="0 0 60 30" className="h-full w-full" aria-hidden="true">
        <rect x={0} y={12} width={60} height={6} fill={C.wall} />
        <rect x={14} y={12.5} width={32} height={5} fill="#F7FBFD" />
        <line x1={14} y1={15} x2={46} y2={15} stroke="#7FA9C4" strokeWidth={1.4} />
      </svg>
    );
  }
  const f: Furniture = { id: "icon", kind, name: "", x: 0, y: 0, w, d };
  const room: Room = { id: "icon", name: "", w, d, furniture: [f], gap: null, placed: [] };
  const vh = Math.max(d, 70) * 1.12, vw = Math.max(w * 1.08, vh * 2.3);
  return (
    <svg viewBox={`${(w - vw) / 2} ${(d - vh) / 2} ${vw} ${vh}`} className="h-full w-full" aria-hidden="true">
      <Piece f={f} room={room} on={false} hot={false} />
    </svg>
  );
}

/** The gap: a faint yellow patch with a dashed outline. Its size shows on the rulers. */
function GapMark({ g, on }: { g: { x: number; y: number; w: number; d: number }; on: boolean }) {
  return (
    <rect x={g.x} y={g.y} width={g.w} height={g.d} fill="rgba(245,196,0,0.16)" stroke={on ? "var(--color-ink)" : "rgba(31,36,51,0.45)"}
      strokeWidth={on ? 1.5 : 1} strokeDasharray={on ? "5 4" : "3 3"} />
  );
}
