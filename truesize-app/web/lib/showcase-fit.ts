import type { FitResult, FitSpace } from "./api";

// Match Python fit.py at exact ties. toFixed handles the other binary floating point values.
function roundMm(value: number) {
  const quarters = value * 4;
  if (Number.isInteger(quarters) && quarters % 2 !== 0) {
    const lower = Math.floor(value * 10);
    return (lower % 2 === 0 ? lower : lower + 1) / 10;
  }
  return Number(value.toFixed(1));
}

export function showcaseFit(space: FitSpace, size: [number, number, number], clearance: number): FitResult {
  const spaceWidth = space.width;
  if (spaceWidth == null) throw new Error("Type the width of your space.");
  for (const [axis, mm] of Object.entries(space)) {
    if (mm != null && !(mm >= 1 && mm <= 20000)) throw new Error(`The ${axis} of the space must be between 1 mm and 20 m`);
  }
  const [a, b, height] = size;
  const length = Math.max(a, b), width = Math.min(a, b);
  const measure = (along: number, across: number) => {
    const each_side = roundMm((spaceWidth - along) / 2);
    const depth = space.depth == null ? null : roundMm(space.depth - across);
    const up = space.height == null ? null : roundMm(space.height - height);
    const short = [
      roundMm(Math.max(0, 2 * (clearance - each_side))),
      depth == null ? 0 : roundMm(Math.max(0, clearance - depth)),
      up == null ? 0 : roundMm(Math.max(0, clearance - up)),
    ];
    return { along, spare: { each_side, depth, height: up }, short, total: short[0] + short[1] + short[2] };
  };
  const straight = measure(length, width), rotated = measure(width, length);
  const turned = straight.total > 0 && rotated.total < straight.total;
  const pick = turned ? rotated : straight;
  const fits = pick.total === 0;
  const cm = (mm: number) => `${Math.floor(Math.abs(mm) + 0.5) / 10} cm`;
  const join = (parts: string[]) => parts.length === 1 ? parts[0] : parts.slice(0, -1).join(", ") + " and " + parts.at(-1);
  let answer;
  if (fits) {
    const head = turned ? `Fits if you turn it, with its ${cm(roundMm(pick.along))} side along the gap.` : "Fits.";
    const parts = [`${cm(pick.spare.each_side)} spare on each side`];
    if (pick.spare.depth != null) parts.push(`${cm(pick.spare.depth)} in depth`);
    if (pick.spare.height != null) parts.push(`${cm(pick.spare.height)} above`);
    answer = `${head} ${join(parts)}.`;
  } else {
    const short = pick.short.flatMap((mm, i) => mm ? [`${cm(mm)} too ${["wide", "deep", "tall"][i]}`] : []);
    answer = turned ? `Does not fit. Turned, with its ${cm(roundMm(pick.along))} side along the gap, it is still ${join(short)}.`
      : `Does not fit. It is ${join(short)}. Turning it does not help.`;
  }
  return {
    fits, turned, turning_helps: fits && turned, space_mm: space,
    product_mm: { length: roundMm(length), width: roundMm(width), height: roundMm(height) },
    clearance_mm: clearance, spare_mm: pick.spare, answer, source: "form",
  };
}
