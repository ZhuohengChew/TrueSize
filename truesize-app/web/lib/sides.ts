/** The photo views and the order the camera goes through them. The four sides are in walking order round the
 *  product; top and bottom are optional (they only replace the guessed top and underside colours). */

export const SIDES = ["front", "left", "back", "right"] as const;
export const VIEWS = [...SIDES, "top", "bottom"] as const;
export type View = (typeof VIEWS)[number];
export type Side = (typeof SIDES)[number];

export const VIEW_NAME: Record<View, string> = {
  front: "Front", left: "Left", back: "Back", right: "Right", top: "Top", bottom: "Bottom",
};

export const isSide = (v: string): v is Side => (SIDES as readonly string[]).includes(v);

/** The side to take after `from`: the first side not taken yet, going on round the product from `from` (from the
 *  front after top or bottom). null when all four sides are taken. */
export function nextMissing(taken: ReadonlySet<string>, from: View | null): Side | null {
  const start = from && isSide(from) ? SIDES.indexOf(from) + 1 : 0;
  for (let i = 0; i < SIDES.length; i++) {
    const v = SIDES[(start + i) % SIDES.length];
    if (!taken.has(v)) return v;
  }
  return null;
}

/** How a view shows in the camera's side row and on the orbit. */
export type SideState = "done" | "retake" | "now" | "todo";
