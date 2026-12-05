import type { Placed, Room } from "./room";

/** Room plan geometry, in cm on a plan seen from above. Pure functions, no React.
 *  SPARE is the room kept free around an item: the same 1 cm as the backend fit check (config.FIT_CLEARANCE_MM). */
export const SPARE = 1;

export type Rect = { x: number; y: number; w: number; d: number };

const overlaps = (a: Rect, b: Rect, gap = 0) =>
  a.x - gap < b.x + b.w && a.x + a.w + gap > b.x && a.y - gap < b.y + b.d && a.y + a.d + gap > b.y;

/** Keep a rectangle inside the walls. Products keep `spare` from each wall when the room is big enough;
 *  furniture and the gap may stand against a wall (spare 0). */
export function clampToRoom(room: Pick<Room, "w" | "d">, r: Rect, spare = SPARE): Rect {
  const lo = (size: number, inner: number) => (inner + 2 * spare <= size ? spare : 0);
  const x = Math.min(Math.max(r.x, lo(room.w, r.w)), Math.max(0, room.w - r.w - lo(room.w, r.w)));
  const y = Math.min(Math.max(r.y, lo(room.d, r.d)), Math.max(0, room.d - r.d - lo(room.d, r.d)));
  return { ...r, x, y };
}

/** What the rectangle runs into, with SPARE kept free. On the floor (no `on`): furniture and the products standing
 *  on the floor. On top of something: only the other products on that same thing. */
export function hitBy(room: Room, r: Rect, selfId?: string, on?: string): string | null {
  if (!on) for (const f of room.furniture) if (f.kind !== "window" && overlaps(r, f, SPARE)) return `the ${f.name.toLowerCase()}`;
  for (const p of room.placed) if (p.id !== selfId && p.on === on && overlaps(r, p, SPARE)) return shortName(p.title);
  return null;
}

export const centreOn = (r: Rect, s: Rect) => {
  const cx = r.x + r.w / 2, cy = r.y + r.d / 2;
  return cx >= s.x && cx <= s.x + s.w && cy >= s.y && cy <= s.y + s.d;
};

/** A piece of furniture or a product by id, with the name a sentence uses for it. */
function thing(room: Room, id: string): (Rect & { name: string }) | null {
  const f = room.furniture.find(x => x.id === id);
  if (f) return { x: f.x, y: f.y, w: f.w, d: f.d, name: `the ${f.name.toLowerCase()}` };
  const p = room.placed.find(x => x.id === id);
  return p ? { x: p.x, y: p.y, w: p.w, d: p.d, name: shortName(p.title) } : null;
}

/** What a product sits on. null on the floor, or when that thing is gone. */
export const holderOf = (room: Room, p: Placed) => (p.on ? thing(room, p.on) : null);
export const nameOf = (room: Room, id: string) => thing(room, id)?.name ?? "it";

/** Everything stacked on `id`, however high: what sits on it, what sits on those, and so on. */
export function stackedOn(room: Room, id: string): Placed[] {
  const out: Placed[] = [], seen = new Set([id]);
  for (let i = -1; i < out.length; i++) {
    const under = i < 0 ? id : out[i].id;
    for (const p of room.placed) if (p.on === under && !seen.has(p.id)) { seen.add(p.id); out.push(p); }
  }
  return out;
}

/** The products as the "In this room" list shows them: each one followed by what sits on it, one step in.
 *  Something on furniture is a step 0 row; the furniture is not in that list. */
export function stackRows(room: Room): { p: Placed; depth: number }[] {
  const rows: { p: Placed; depth: number }[] = [];
  const walk = (p: Placed, depth: number) => {
    rows.push({ p, depth });
    for (const k of room.placed) if (k.on === p.id) walk(k, depth + 1);
  };
  for (const p of room.placed) if (!room.placed.some(q => q.id === p.on)) walk(p, 0);
  return rows;
}

/** The products in drawing order: what stands on the floor or on furniture first, then what sits on those. */
export function byStack(room: Room): Placed[] {
  const depth = new Map(stackRows(room).map(r => [r.p.id, r.depth]));
  return room.placed.map((p, i) => ({ p, i, n: depth.get(p.id) ?? 0 })).sort((a, b) => a.n - b.n || a.i - b.i).map(x => x.p);
}

/** The topmost thing under the middle of a product that it could be put on: another product, or furniture other
 *  than a door or a window. Never the product itself or anything stacked on it. */
function underneath(room: Room, p: Placed): string | undefined {
  const skip = new Set([p.id, ...stackedOn(room, p.id).map(x => x.id)]);
  for (const q of byStack(room).reverse()) if (!skip.has(q.id) && centreOn(p, q)) return q.id;
  for (const f of [...room.furniture].reverse()) if (f.kind !== "door" && f.kind !== "window" && centreOn(p, f)) return f.id;
  return undefined;
}

/** Where a product being moved ends up if let go here: on `on`, the thing under its middle (none: the floor).
 *  fits: on the floor or what it already sits on, with nothing in the way. ask: on something new with room on it;
 *  the buyer is asked first. blocked: something is in the way. */
export type Landing = { kind: "fits" | "blocked"; on?: string } | { kind: "ask"; on: string };
export function landing(room: Room, p: Placed): Landing {
  const on = underneath(room, p);
  if (hitBy(room, p, p.id, on)) return { kind: "blocked", on };
  return on === undefined || on === p.on ? { kind: "fits", on } : { kind: "ask", on };
}

/** The room with the furniture or product `id` moved to `at`, and everything stacked on it moved along.
 *  A moved product sits on `on` afterwards (none: the floor). */
export function moveWithStack(room: Room, id: string, at: { x: number; y: number }, on?: string): Room {
  const r = room.furniture.find(f => f.id === id) ?? room.placed.find(p => p.id === id);
  if (!r) return room;
  const dx = at.x - r.x, dy = at.y - r.y, kids = new Set(stackedOn(room, id).map(p => p.id));
  return {
    ...room,
    furniture: room.furniture.map(f => (f.id === id ? { ...f, x: at.x, y: at.y } : f)),
    placed: room.placed.map(p => (p.id === id ? { ...p, x: at.x, y: at.y, on }
      : kids.has(p.id) ? { ...p, ...clampToRoom(room, { x: p.x + dx, y: p.y + dy, w: p.w, d: p.d }) } : p)),
  };
}

/** The room with product `id` turned a quarter onto `spot` (its new rect, w and d swapped), and everything stacked
 *  on it turned along around its middle. */
export function turnWithStack(room: Room, id: string, spot: Rect): Room {
  const p = room.placed.find(x => x.id === id);
  if (!p) return room;
  const cx = p.x + p.w / 2, cy = p.y + p.d / 2, nx = spot.x + spot.w / 2, ny = spot.y + spot.d / 2;
  const kids = new Set(stackedOn(room, id).map(k => k.id));
  return {
    ...room,
    placed: room.placed.map(x => {
      if (x.id === id) return { ...x, x: spot.x, y: spot.y, w: spot.w, d: spot.d };
      if (!kids.has(x.id)) return x;
      const ox = x.x + x.w / 2 - cx, oy = x.y + x.d / 2 - cy;
      return { ...x, ...clampToRoom(room, { x: nx - oy - x.d / 2, y: ny + ox - x.w / 2, w: x.d, d: x.w }) };
    }),
  };
}

export const shortName = (title: string) => {
  const t = title.split(/[,(]/)[0].trim();
  return t.length > 28 ? `${t.slice(0, 26).trim()}…` : t;
};

const inside = (r: Rect, g: Rect) => r.x >= g.x - 0.01 && r.y >= g.y - 0.01 && r.x + r.w <= g.x + g.w + 0.01 && r.y + r.d <= g.y + g.d + 0.01;

export type Verdict =
  | { kind: "blocked"; by: string }
  | { kind: "on"; name: string; over: boolean }
  | { kind: "gap"; left: number; right: number }
  | { kind: "tight"; side: "width" | "depth"; short: number }
  | { kind: "floor" };

/** Where a placed product stands: blocked by something; on top of something (over: wider than its top, so it
 *  hangs over the edge); in the gap with SPARE free on both sides and behind it (the backend fit check's rule);
 *  in the gap but too tight (short: how much wider the gap would need to be, 0 when it is only placed off centre);
 *  or on open floor. */
export function verdict(room: Room, p: Placed): Verdict {
  if (!inside(p, { x: 0, y: 0, w: room.w, d: room.d })) return { kind: "blocked", by: "the wall" };
  const holder = holderOf(room, p);
  const by = hitBy(room, p, p.id, holder ? p.on : undefined);
  if (by) return { kind: "blocked", by };
  if (holder) return { kind: "on", name: holder.name, over: !inside(p, holder) };
  const g = room.gap;
  if (g && inside(p, g)) {
    const left = round1(p.x - g.x), right = round1(g.x + g.w - p.x - p.w);
    if (left >= SPARE - 0.01 && right >= SPARE - 0.01 && g.d - p.d >= SPARE - 0.01) return { kind: "gap", left, right };
    const shortW = round1(Math.max(0, p.w + 2 * SPARE - g.w)), shortD = round1(Math.max(0, p.d + SPARE - g.d));
    return shortD > shortW ? { kind: "tight", side: "depth", short: shortD } : { kind: "tight", side: "width", short: shortW };
  }
  return { kind: "floor" };
}

const round1 = (v: number) => Math.round(v * 10) / 10;

/** A spot centred in the gap for a w × d item, with SPARE free on both sides and behind it; null if it does not fit. */
export function gapSpot(room: Room, w: number, d: number, turned = false): (Rect & { turned: boolean }) | null {
  const g = room.gap;
  if (!g || w + 2 * SPARE > g.w || d + SPARE > g.d) return null;
  const r = clampToRoom(room, { x: g.x + (g.w - w) / 2, y: g.y + SPARE, w, d });
  return inside(r, g) && !hitBy(room, r) ? { ...r, turned } : null;
}

/** A free spot for a w × d item: in the gap when it fits there, otherwise the first free spot on a 5 cm grid
 *  from the back left corner. null when the room has no room for it. */
export function findSpot(room: Room, w: number, d: number, turned = false): (Rect & { turned: boolean }) | null {
  const inGap = gapSpot(room, w, d, turned);
  if (inGap) return inGap;
  // keep SPARE from the far walls too when the room is big enough
  const xEnd = room.w - (w + 2 * SPARE <= room.w ? SPARE : 0), yEnd = room.d - (d + 2 * SPARE <= room.d ? SPARE : 0);
  for (let y = SPARE; y + d <= yEnd; y += 5) {
    for (let x = SPARE; x + w <= xEnd; x += 5) {
      const r = { x, y, w, d };
      if (!hitBy(room, r)) return { ...r, turned };
    }
  }
  return null;
}

/** A tape ruler on the plan, in cm: from (x1, y1) to (x2, y2), level or upright. */
export type Ruler = { x1: number; y1: number; x2: number; y2: number; cm: number };

/** The tape rulers for one thing: on each side, the distance to the nearest wall, piece of furniture or placed
 *  product (the gap is open floor, so it does not count). The gap itself shows its width and depth. */
export function rulersFor(room: Room, t: { type: "placed" | "furniture" | "gap"; id: string }): Ruler[] {
  if (t.type === "gap") {
    const g = room.gap;
    if (!g) return [];
    return [
      { x1: g.x, y1: g.y + g.d / 2, x2: g.x + g.w, y2: g.y + g.d / 2, cm: round1(g.w) },
      { x1: g.x + g.w / 2, y1: g.y, x2: g.x + g.w / 2, y2: g.y + g.d, cm: round1(g.d) },
    ];
  }
  const r: Rect | undefined = t.type === "furniture" ? room.furniture.find(f => f.id === t.id) : room.placed.find(p => p.id === t.id);
  if (!r) return [];
  const others: Rect[] = [
    ...room.furniture.filter(f => f.kind !== "window" && !(t.type === "furniture" && f.id === t.id)),
    ...room.placed.filter(p => !(t.type === "placed" && p.id === t.id)),
  ];
  const spanY = (o: Rect) => [Math.max(r.y, o.y), Math.min(r.y + r.d, o.y + o.d)];
  const spanX = (o: Rect) => [Math.max(r.x, o.x), Math.min(r.x + r.w, o.x + o.w)];
  const midY = r.y + r.d / 2, midX = r.x + r.w / 2;
  // [distance, where the tape runs across]; the walls first, then anything nearer on the same line of sight
  let left: [number, number] = [r.x, midY], right: [number, number] = [room.w - r.x - r.w, midY];
  let up: [number, number] = [r.y, midX], down: [number, number] = [room.d - r.y - r.d, midX];
  for (const o of others) {
    const [ya, yb] = spanY(o), [xa, xb] = spanX(o);
    if (yb - ya > 0.5) {
      if (o.x + o.w <= r.x + 0.5 && r.x - o.x - o.w < left[0]) left = [r.x - o.x - o.w, (ya + yb) / 2];
      if (o.x >= r.x + r.w - 0.5 && o.x - r.x - r.w < right[0]) right = [o.x - r.x - r.w, (ya + yb) / 2];
    }
    if (xb - xa > 0.5) {
      if (o.y + o.d <= r.y + 0.5 && r.y - o.y - o.d < up[0]) up = [r.y - o.y - o.d, (xa + xb) / 2];
      if (o.y >= r.y + r.d - 0.5 && o.y - r.y - r.d < down[0]) down = [o.y - r.y - r.d, (xa + xb) / 2];
    }
  }
  const out: Ruler[] = [];
  // touching (under 1 cm) needs no tape
  if (left[0] >= 1) out.push({ x1: r.x - left[0], y1: left[1], x2: r.x, y2: left[1], cm: round1(left[0]) });
  if (right[0] >= 1) out.push({ x1: r.x + r.w, y1: right[1], x2: r.x + r.w + right[0], y2: right[1], cm: round1(right[0]) });
  if (up[0] >= 1) out.push({ x1: up[1], y1: r.y - up[0], x2: up[1], y2: r.y, cm: round1(up[0]) });
  if (down[0] >= 1) out.push({ x1: down[1], y1: r.y + r.d, x2: down[1], y2: r.y + r.d + down[0], cm: round1(down[0]) });
  return out;
}
