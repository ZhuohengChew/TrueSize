"use client";
import { useSyncExternalStore } from "react";
import type { Badge } from "./api";
import { byStack, centreOn, clampToRoom, findSpot, gapSpot, hitBy, holderOf, moveWithStack, type Rect } from "./plan";

/** The buyer's rooms, kept in this browser like the cart. Saving rooms per person would be a data-model change,
 *  so for the demo the browser is enough. Every size is in cm, on a plan seen from above: x runs along the back
 *  wall from left to right, y from the back wall towards the front of the room. */

/** window: drawn in the wall it touches; products can stand under it. cabinet: a low one, like a TV console. */
export type Kind = "bed" | "wardrobe" | "desk" | "sofa" | "table" | "chair" | "cabinet" | "plant" | "door" | "window" | "other";
export type Furniture = { id: string; kind: Kind; name: string; x: number; y: number; w: number; d: number };
/** The free space the buyer wants to fill, for example the gap between the wall and the bed. */
export type Gap = { name: string; x: number; y: number; w: number; d: number };
/** A product tried in the room. w and d are its measured floor size as it stands now (turning swaps them).
 *  on: the id of the furniture or product it sits on, for example a lamp on a bedside table; absent on the floor. */
export type Placed = {
  id: string; productId: number; variantId: number | null; title: string; cover: string | null; badge: Badge | null;
  w: number; d: number; x: number; y: number; on?: string;
};
export type Room = { id: string; name: string; w: number; d: number; furniture: Furniture[]; gap: Gap | null; placed: Placed[] };
type Store = { rooms: Room[]; active: string | null };

const KEY = "truesize_rooms";
const EVENT = "truesize-rooms";
const EMPTY: Store = { rooms: [], active: null };
let cache: { raw: string | null; store: Store } = { raw: null, store: EMPTY };

/** A room or gap name inside a sentence: "Bedside gap" -> "bedside gap", but "IKEA alcove" and "TV wall" keep their
 *  capitals. Empty names fall back to `fallback`. */
export const inSentence = (name: string, fallback = "gap") => {
  const n = name.trim();
  if (!n) return fallback;
  return /^[A-Z][a-z]/.test(n) ? n[0].toLowerCase() + n.slice(1) : n;
};

export const newId = () => Math.random().toString(36).slice(2, 10);

function read(): Store {
  let raw: string | null = null;
  try { raw = localStorage.getItem(KEY); } catch {}
  if (raw === cache.raw) return cache.store;
  let store = EMPTY;
  try {
    const v = JSON.parse(raw || "null");
    if (v && Array.isArray(v.rooms)) store = { rooms: v.rooms, active: typeof v.active === "string" ? v.active : null };
  } catch {}
  cache = { raw, store };
  return store;
}

function write(store: Store) {
  try { localStorage.setItem(KEY, JSON.stringify(store)); } catch {}
  window.dispatchEvent(new Event(EVENT));
}

function subscribe(fn: () => void) {
  window.addEventListener(EVENT, fn);
  window.addEventListener("storage", fn);
  return () => { window.removeEventListener(EVENT, fn); window.removeEventListener("storage", fn); };
}

/** null while the page is not yet in the browser (the rooms live in localStorage). */
export function useRooms(): (Store & { current: Room | null }) | null {
  const store = useSyncExternalStore(subscribe, read, () => null);
  if (!store) return null;
  const current = store.rooms.find(r => r.id === store.active) ?? store.rooms[0] ?? null;
  return { ...store, current };
}

export function saveRoom(room: Room, makeActive = false) {
  const s = read();
  const rooms = s.rooms.some(r => r.id === room.id) ? s.rooms.map(r => (r.id === room.id ? room : r)) : [...s.rooms, room];
  // without makeActive the shop keeps checking the room it showed (the first room when none was chosen)
  write({ rooms, active: makeActive ? room.id : s.active ?? rooms[0]?.id ?? null });
}

export function updateRoom(id: string, change: (r: Room) => Room) {
  const s = read();
  const room = s.rooms.find(r => r.id === id);
  if (room) saveRoom(change(room));
}

export function removeRoom(id: string) {
  const s = read();
  const rooms = s.rooms.filter(r => r.id !== id);
  write({ rooms, active: s.active === id ? rooms[0]?.id ?? null : s.active });
}

export function setActiveRoom(id: string) {
  write({ ...read(), active: id });
}

/** The bedroom from the design canvas: a double bed against the back wall, a wardrobe, the door, and a 45 cm gap
 *  between the left wall and the bed for a bedside table. */
export function sampleBedroom(): Room {
  return {
    id: newId(), name: "Bedroom", w: 300, d: 360,
    furniture: [
      { id: newId(), kind: "bed", name: "Bed", x: 45, y: 0, w: 150, d: 200 },
      { id: newId(), kind: "wardrobe", name: "Wardrobe", x: 240, y: 248, w: 60, d: 112 },
      { id: newId(), kind: "door", name: "Door", x: 0, y: 280, w: 80, d: 80 },
    ],
    gap: { name: "Bedside gap", x: 0, y: 0, w: 45, d: 45 },
    placed: [],
  };
}

export function blankRoom(name: string, w: number, d: number): Room {
  return { id: newId(), name: name.trim() || "My room", w, d, furniture: [], gap: null, placed: [] };
}

/** One standard size of a shelf piece. name is what the piece is called on the plan ("Queen bed"), label what the
 *  size picker shows ("Queen"). w runs along the wall, d into the room, in cm. */
export type ShelfSize = { label: string; name: string; w: number; d: number };
/** A piece on the furniture shelf: not a product, a stand-in in a standard size to picture the room with.
 *  pick: the size shown first. */
export type ShelfItem = { key: string; kind: Kind; title: string; sizes: ShelfSize[]; pick?: number };

const one = (name: string, w: number, d: number): ShelfSize[] => [{ label: "", name, w, d }];

/** The furniture shelf, in common Malaysian and Singapore sizes. Beds are mattress sizes (a frame adds a few cm);
 *  the rest are typical catalogue sizes, so the buyer can type their own. */
export const SHELF: { key: string; name: string; items: ShelfItem[] }[] = [
  {
    key: "bedroom", name: "Bedroom", items: [
      { key: "bed", kind: "bed", title: "Bed", pick: 2, sizes: [
        { label: "Single", name: "Single bed", w: 91, d: 190 },
        { label: "Super single", name: "Super single bed", w: 107, d: 190 },
        { label: "Queen", name: "Queen bed", w: 152, d: 190 },
        { label: "King", name: "King bed", w: 183, d: 190 },
        { label: "Super king", name: "Super king bed", w: 200, d: 200 },
      ] },
      { key: "wardrobe", kind: "wardrobe", title: "Wardrobe", pick: 1, sizes: [
        { label: "2-door", name: "2-door wardrobe", w: 90, d: 60 },
        { label: "3-door", name: "3-door wardrobe", w: 135, d: 60 },
        { label: "4-door", name: "4-door wardrobe", w: 180, d: 60 },
      ] },
      { key: "bedside", kind: "table", title: "Bedside table", sizes: one("Bedside table", 45, 40) },
      { key: "dresser", kind: "desk", title: "Dressing table", sizes: one("Dressing table", 100, 45) },
      { key: "desk", kind: "desk", title: "Study desk", sizes: one("Study desk", 120, 60) },
      { key: "chair", kind: "chair", title: "Chair", sizes: one("Chair", 50, 50) },
    ],
  },
  {
    key: "living", name: "Living & dining", items: [
      { key: "sofa", kind: "sofa", title: "Sofa", pick: 1, sizes: [
        { label: "2-seater", name: "2-seater sofa", w: 150, d: 85 },
        { label: "3-seater", name: "3-seater sofa", w: 200, d: 90 },
      ] },
      { key: "armchair", kind: "chair", title: "Armchair", sizes: one("Armchair", 80, 80) },
      { key: "coffee", kind: "table", title: "Coffee table", sizes: one("Coffee table", 100, 50) },
      { key: "tv", kind: "cabinet", title: "TV console", sizes: one("TV console", 160, 40) },
      { key: "dining", kind: "table", title: "Dining table", sizes: [
        { label: "4 seats", name: "Dining table", w: 120, d: 75 },
        { label: "6 seats", name: "Dining table", w: 160, d: 90 },
      ] },
      { key: "dining-chair", kind: "chair", title: "Dining chair", sizes: one("Dining chair", 45, 50) },
      { key: "shoes", kind: "cabinet", title: "Shoe cabinet", sizes: one("Shoe cabinet", 80, 35) },
      { key: "plant", kind: "plant", title: "Plant", sizes: one("Plant", 40, 40) },
    ],
  },
  {
    key: "walls", name: "Doors & windows", items: [
      { key: "door", kind: "door", title: "Door", sizes: [
        { label: "Room door", name: "Door", w: 80, d: 80 },
        { label: "Main door", name: "Door", w: 90, d: 90 },
      ] },
      { key: "window", kind: "window", title: "Window", sizes: [120, 150, 180, 240].map(w => ({ label: `${(w / 100).toFixed(1)} m`, name: "Window", w, d: 8 })) },
    ],
  },
];

/** The shelf size a piece still has (same name, either way round), or null once the buyer changed it. */
export function standardOf(f: Pick<Furniture, "kind" | "name" | "w" | "d">): ShelfSize | null {
  for (const g of SHELF) for (const it of g.items) {
    if (it.kind !== f.kind) continue;
    for (const s of it.sizes) if (s.name === f.name && ((s.w === f.w && s.d === f.d) || (s.w === f.d && s.d === f.w))) return s;
  }
  return null;
}

/** The shelf piece a piece of furniture came from: by its name, or else the first one of its kind. */
export function shelfItemOf(f: Pick<Furniture, "kind" | "name">): ShelfItem | null {
  const all = SHELF.flatMap(g => g.items).filter(it => it.kind === f.kind);
  return all.find(it => it.sizes.some(s => s.name === f.name)) ?? all[0] ?? null;
}

// names the plan already says with its drawing; earlier rooms used the first four
const PLAIN = new Set(["Bed", "Double bed", "Single bed", "Wardrobe", "Desk", "Sofa", "Table", ...SHELF.flatMap(g => g.items.flatMap(it => it.sizes.map(s => s.name)))]);
/** False once the buyer has given a piece a name of their own. */
export const plainName = (name: string) => PLAIN.has(name);

/** The free spot nearest to r on a 5 cm grid, so a piece never lands on furniture or a placed product (the gap
 *  is open floor). alongWall keeps r's y, for a door. r itself when nothing is free. */
function nearestFree(room: Room, r: Rect, alongWall = false): Rect {
  const free = { ...room, gap: null };
  if (!hitBy(free, r)) return r;
  let best: Rect | null = null, far = Infinity;
  const steps = (at: number, hi: number) => {
    const out = [hi];
    for (let v = at % 5; v < hi; v += 5) out.push(v);
    return out;
  };
  for (const y of alongWall ? [r.y] : steps(r.y, room.d - r.d)) {
    for (const x of steps(r.x, room.w - r.w)) {
      const dist = (x - r.x) ** 2 + (y - r.y) ** 2;
      if (dist < far && !hitBy(free, { ...r, x, y })) { best = { ...r, x, y }; far = dist; }
    }
  }
  return best ?? r;
}

/** A product taken off what it sits on: where it is when that floor spot is free, else on the free floor spot
 *  nearest to it, with what sits on it moving along. null when the floor has no room for it. */
export function offToFloor(room: Room, id: string): Room | null {
  const p = room.placed.find(x => x.id === id);
  if (!p) return null;
  const others = { ...room, gap: null, placed: room.placed.filter(x => x.id !== id) };
  const spot = nearestFree(others, clampToRoom(room, p));
  return hitBy(others, spot) ? null : moveWithStack(room, id, spot);
}

/** A product whose support is gone, or no longer under its middle (moved, turned, resized or removed), goes back
 *  to the floor. Supports first, so what sits on a product that moves goes along with it. */
export function settle(room: Room): Room {
  let r = room;
  for (const { id } of byStack(room)) {
    const p = r.placed.find(x => x.id === id);
    if (!p?.on) continue;
    const holder = holderOf(r, p);
    if (holder && centreOn(p, holder)) continue;
    r = offToFloor(r, id) ?? moveWithStack(r, id, p);
  }
  return r;
}

/** A shelf piece in the room. With a point (where it was dropped on the plan) it goes on the free spot nearest
 *  to it; without one, on the first free spot. A window goes in the wall nearest the point (the back wall without
 *  one), a door in the front wall, where the plan draws its swing, clear of the doors already there. */
export function shelfPiece(room: Room, item: ShelfItem, size: ShelfSize, at?: { x: number; y: number }): Furniture {
  const base = { id: newId(), kind: item.kind, name: size.name };
  const clamp = (v: number, hi: number) => Math.round(Math.min(Math.max(0, v), Math.max(0, hi)));
  if (item.kind === "window") {
    const p = at ?? { x: room.w / 2, y: 0 };
    const near = { top: p.y, bottom: room.d - p.y, left: p.x, right: room.w - p.x };
    const side = (Object.keys(near) as (keyof typeof near)[]).reduce((a, b) => (near[b] < near[a] ? b : a));
    if (side === "top" || side === "bottom") {
      const len = Math.min(size.w, room.w);
      return { ...base, x: clamp(p.x - len / 2, room.w - len), y: side === "top" ? 0 : room.d - size.d, w: len, d: size.d };
    }
    const len = Math.min(size.w, room.d);
    return { ...base, x: side === "left" ? 0 : room.w - size.d, y: clamp(p.y - len / 2, room.d - len), w: size.d, d: len };
  }
  const w = Math.min(size.w, room.w), d = Math.min(size.d, room.d);
  if (item.kind === "door") return { ...base, ...nearestFree(room, { x: clamp((at?.x ?? 15 + w / 2) - w / 2, room.w - w), y: room.d - d, w, d }, true) };
  if (at) return { ...base, ...nearestFree(room, { x: clamp(at.x - w / 2, room.w - w), y: clamp(at.y - d / 2, room.d - d), w, d }) };
  // furniture may stand against the walls: the free spot nearest the back left corner, else turned
  for (const r of [{ x: 0, y: 0, w, d }, { x: 0, y: 0, w: d, d: w }]) {
    const spot = nearestFree(room, r);
    const inside = spot.x >= 0 && spot.y >= 0 && spot.x + spot.w <= room.w && spot.y + spot.d <= room.d;
    if (inside && !hitBy({ ...room, gap: null }, spot)) return { ...base, ...spot };
  }
  return { ...base, x: 0, y: 0, w, d };
}

/** Empty rooms in common sizes for Singapore HDB flats and Malaysian condos, each with a door on the front wall
 *  and a window on the back wall. Sizes are typical figures from furniture and property guides, not official
 *  ones: an HDB 4-room master bedroom is about 3.2 × 3.6 m, its common bedrooms about 2.8 × 3.0 m and its living
 *  room about 4.5 m wide and 3.5 to 4 m deep; a condo master bedroom is 13 to 16 m². Windows are sized for the
 *  Malaysian by-law of at least 10% of the floor area (1.2 to 2.4 m wide at about 1 m high). */
export const STANDARD_ROOMS = [
  { key: "common", name: "Common bedroom", w: 280, d: 300, door: 80, window: 120 },
  { key: "master", name: "Master bedroom", w: 320, d: 360, door: 80, window: 150 },
  { key: "condo-master", name: "Condo master bedroom", w: 360, d: 400, door: 80, window: 180 },
  { key: "living", name: "Living room", w: 450, d: 380, door: 90, window: 240 },
] as const;

export function standardRoom(s: (typeof STANDARD_ROOMS)[number], name: string = s.name): Room {
  return {
    id: newId(), name, w: s.w, d: s.d, gap: null, placed: [],
    furniture: [
      { id: newId(), kind: "door", name: "Door", x: 15, y: s.d - s.door, w: s.door, d: s.door },
      { id: newId(), kind: "window", name: "Window", x: Math.round((s.w - s.window) / 2), y: 0, w: s.window, d: 8 },
    ],
  };
}

/** "Bedroom", or "Bedroom 2" when the buyer already has a room by that name ("Bedroom 3" for a copy of "Bedroom 2"). */
export function freeName(rooms: Room[], name: string): string {
  const taken = new Set(rooms.map(r => r.name));
  if (!taken.has(name)) return name;
  // "Bedroom 2" counts on from "Bedroom" only when "Bedroom" is a room too; "Unit 5" is a name of its own
  const trimmed = name.replace(/ \d+$/, "");
  const base = trimmed && trimmed !== name && taken.has(trimmed) ? trimmed : name;
  let n = 2;
  while (taken.has(`${base} ${n}`)) n++;
  return `${base} ${n}`;
}

/** A copy of a room under a free name, to try another layout. The shop keeps checking the room it checked. */
export function duplicateRoom(id: string): Room | null {
  const s = read();
  const r = s.rooms.find(x => x.id === id);
  if (!r) return null;
  const ids = new Map([...r.furniture, ...r.placed].map(x => [x.id, newId()]));
  const copy: Room = {
    ...r, id: newId(), name: freeName(s.rooms, r.name), gap: r.gap ? { ...r.gap } : null,
    furniture: r.furniture.map(f => ({ ...f, id: ids.get(f.id)! })),
    placed: r.placed.map(p => ({ ...p, id: ids.get(p.id)!, on: p.on && ids.get(p.on) })),
  };
  saveRoom(copy);
  return copy;
}

/** Waiting to be placed: a product the buyer tapped "Try it in my room" on before having a room. */
const PENDING = "truesize_room_pending";
export function setPending(item: Omit<Placed, "id" | "x" | "y"> | null) {
  try { if (item) sessionStorage.setItem(PENDING, JSON.stringify({ item, at: Date.now() })); else sessionStorage.removeItem(PENDING); } catch {}
}
/** The waiting product, if it was asked for in the last 30 minutes. Reading it clears it. */
export function takePending(): Omit<Placed, "id" | "x" | "y"> | null {
  try {
    const raw = sessionStorage.getItem(PENDING);
    sessionStorage.removeItem(PENDING);
    const v = raw ? JSON.parse(raw) : null;
    return v?.item && Date.now() - v.at < 30 * 60 * 1000 ? v.item : null;
  } catch { return null; }
}

/** Put a product in the room: in the gap when it fits there, otherwise on the first free spot. The same product
 *  in the same colour is moved there again rather than added twice. Returns the placed item's id. */
export function placeInRoom(roomId: string, item: Omit<Placed, "id" | "x" | "y">): string | null {
  const room = read().rooms.find(r => r.id === roomId);
  if (!room) return null;
  const old = room.placed.find(p => p.productId === item.productId && p.variantId === item.variantId);
  const id = old?.id ?? newId();
  const others = { ...room, placed: room.placed.filter(p => p.id !== id) };
  // the gap first, either way round (the fit check also tries it turned), then open floor
  const spot = gapSpot(others, item.w, item.d) ?? gapSpot(others, item.d, item.w, true)
    ?? findSpot(others, item.w, item.d) ?? findSpot(others, item.d, item.w, true);
  const turned = spot?.turned ?? false;
  const placed: Placed = {
    ...item, id, w: turned ? item.d : item.w, d: turned ? item.w : item.d,
    x: spot?.x ?? Math.max(0, (room.w - item.w) / 2), y: spot?.y ?? Math.max(0, (room.d - item.d) / 2),
  };
  // what sat on it before goes back to the floor
  saveRoom(settle({ ...others, placed: [...others.placed, placed] }));  // trying a product in a room does not change the room the shop checks
  return id;
}
