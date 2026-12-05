/** The size check's maths on the phone, so the width updates while the seller drags. It is the same as
 *  api/app/size_check.py, which measures again when the photo is saved and decides.
 *
 *  Points are fractions (0 to 1) of the upright photo. The reference lies flat on the floor with its long side
 *  against the bottom of the product's longest side; its corners go far left, far right, near right, near left. A
 *  perspective map is unchanged by scaling the photo, so fractions measure the same as pixels. */

export type Ref = "card" | "a4";
export type Pt = [number, number];
export type Points = { corners: Pt[]; ends: Pt[] };

export const REFS: Record<Ref, { name: string; long: number; short: number; label: string }> = {
  card: { name: "Card", long: 85.6, short: 53.98, label: "Card · 85.6 × 54.0 mm" },
  a4: { name: "A4", long: 297, short: 210, label: "A4 · 297 × 210 mm" },
};

/** Larger items are measured against an A4 sheet: a card is small, so its marking errors grow across a sofa. */
export const refFor = (lengthMm: number | null, widthMm: number | null): Ref =>
  Math.max(lengthMm ?? 0, widthMm ?? 0) >= 600 ? "a4" : "card";

/** Where the guide asks for the reference, and where the width's ends start, as fractions of the photo. */
export function guidePoints(ref: Ref): Points {
  const g = ref === "card"
    ? { farY: 0.64, nearY: 0.74, far: [0.41, 0.59], near: [0.385, 0.615] }
    : { farY: 0.6, nearY: 0.8, far: [0.31, 0.69], near: [0.26, 0.74] };
  return {
    corners: [[g.far[0], g.farY], [g.far[1], g.farY], [g.near[1], g.nearY], [g.near[0], g.nearY]],
    ends: [[0.16, g.farY - 0.012], [0.84, g.farY - 0.012]],
  };
}

/** Solve a x = b (Gaussian elimination with pivoting); null when the points are degenerate. */
function solve(a: number[][], b: number[]): number[] | null {
  const n = b.length;
  const m = a.map((row, i) => [...row, b[i]]);
  for (let c = 0; c < n; c++) {
    let p = c;
    for (let r = c + 1; r < n; r++) if (Math.abs(m[r][c]) > Math.abs(m[p][c])) p = r;
    if (Math.abs(m[p][c]) < 1e-12) return null;
    [m[c], m[p]] = [m[p], m[c]];
    for (let r = 0; r < n; r++) {
      if (r === c) continue;
      const f = m[r][c] / m[c][c];
      for (let k = c; k <= n; k++) m[r][k] -= f * m[c][k];
    }
  }
  return m.map((row, i) => row[n] / row[i]);
}

/** The 3 x 3 map (row by row) from 4 photo points onto 4 floor points. */
function homography(src: Pt[], dst: Pt[]): number[] | null {
  const a: number[][] = [], b: number[] = [];
  src.forEach(([x, y], i) => {
    const [u, v] = dst[i];
    a.push([x, y, 1, 0, 0, 0, -u * x, -u * y]); b.push(u);
    a.push([0, 0, 0, x, y, 1, -v * x, -v * y]); b.push(v);
  });
  const h = solve(a, b);
  return h ? [...h, 1] : null;
}

function toFloor(h: number[], [x, y]: Pt): Pt {
  const w = h[6] * x + h[7] * y + h[8];
  return [(h[0] * x + h[1] * y + h[2]) / w, (h[3] * x + h[4] * y + h[5]) / w];
}

/** True when the outline is a real four-sided shape, its corners going round in order. */
export function outlineOk(c: Pt[]): boolean {
  const turns = c.map((a, i) => {
    const b = c[(i + 1) % 4], d = c[(i + 2) % 4];
    return (b[0] - a[0]) * (d[1] - b[1]) - (b[1] - a[1]) * (d[0] - b[0]);
  });
  return turns.every(t => t > 0) || turns.every(t => t < 0);
}

/** The width between the two ends on the floor, in mm; null while the outline cannot be measured. aspect: the
 *  photo's width over its height, so fractions across and down are the same unit before checking the outline. */
export function measureMm(ref: Ref, p: Points, aspect: number): number | null {
  const px = (q: Pt): Pt => [q[0] * aspect, q[1]];
  const corners = p.corners.map(px);
  if (!outlineOk(corners)) return null;
  const { long, short } = REFS[ref];
  const h = homography(corners, [[0, 0], [long, 0], [long, short], [0, short]]);
  if (!h) return null;
  const [a, b] = p.ends.map(e => toFloor(h, px(e)));
  const mm = Math.hypot(b[0] - a[0], b[1] - a[1]);
  return Number.isFinite(mm) && mm >= 1 && mm <= 5000 ? mm : null;
}

/** The outline grown from its middle, as the backend blurs it (BLUR_GROW in size_check.py). */
export function grown(c: Pt[], by = 0.18): Pt[] {
  const mx = c.reduce((s, q) => s + q[0], 0) / 4, my = c.reduce((s, q) => s + q[1], 0) / 4;
  return c.map(([x, y]) => [mx + (x - mx) * (1 + by), my + (y - my) * (1 + by)]);
}
