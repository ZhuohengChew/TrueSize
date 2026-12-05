"use client";
import { useRef, useState, type PointerEvent } from "react";
import { SHELF, type ShelfItem, type ShelfSize } from "@/lib/room";
import { PlusIcon } from "./icons";
import { PieceIcon } from "./RoomPlan";

export type CarryPhase = "down" | "move" | "up" | "cancel";

export const sizeText = (kind: ShelfItem["kind"], s: Pick<ShelfSize, "w" | "d">) =>
  kind === "window" ? `${(s.w / 100).toFixed(1)} m wide` : `${s.w} × ${s.d} cm`;

/** The furniture shelf: common pieces in standard sizes, to picture the room with. They are stand-ins, not products.
 *  A tap or click adds one to a free spot. With a mouse or pen it can also be dragged onto the plan: onCarry gets
 *  the pointer as it moves and returns true on "up" when it was a drag, so the click that follows adds nothing. */
export default function FurnitureShelf({ group, onAdd, onCarry }: {
  /** the tab shown first */
  group: string;
  onAdd: (item: ShelfItem, size: ShelfSize) => void;
  onCarry: (phase: CarryPhase, item: ShelfItem, size: ShelfSize, e: PointerEvent) => boolean | void;
}) {
  const [tab, setTab] = useState(group);
  const [pick, setPick] = useState<Record<string, number>>({});
  const dragged = useRef(false);
  const items = SHELF.find(g => g.key === tab)?.items ?? [];
  return (
    <div>
      <div className="flex gap-1 rounded-xl bg-sunken p-1" role="group" aria-label="Rooms on the shelf">
        {SHELF.map(g => (
          <button key={g.key} type="button" onClick={() => setTab(g.key)} aria-pressed={tab === g.key}
            className={`h-9 flex-1 whitespace-nowrap rounded-[9px] px-2 text-[12.5px] font-bold ${tab === g.key ? "bg-surface text-ink shadow-sm" : "text-muted hover:text-ink"}`}>
            {g.name}
          </button>
        ))}
      </div>
      <ul className="mt-2.5 grid grid-cols-2 gap-2 min-[440px]:grid-cols-3 md:grid-cols-2 lg:grid-cols-3">
        {items.map(it => {
          const i = pick[it.key] ?? it.pick ?? 0, s = it.sizes[i];
          const many = it.sizes.length > 1;
          return (
            <li key={it.key} className="flex flex-col rounded-xl bg-surface ring-1 ring-inset ring-line hover:ring-ink">
              <button type="button" aria-label={`Add a ${s.name.toLowerCase()}, ${sizeText(it.kind, s)}`}
                onPointerDown={e => {
                  // a finger scrolls the page; only a mouse or pen drags from the shelf
                  if (e.pointerType === "touch" || e.button !== 0) return;
                  dragged.current = false;
                  try { e.currentTarget.setPointerCapture(e.pointerId); } catch {}
                  onCarry("down", it, s, e);
                }}
                onPointerMove={e => { if (e.currentTarget.hasPointerCapture(e.pointerId)) onCarry("move", it, s, e); }}
                onPointerUp={e => {
                  if (!e.currentTarget.hasPointerCapture(e.pointerId)) return;
                  dragged.current = !!onCarry("up", it, s, e);
                  // the click comes straight after; if a browser sends none, the next tap or Enter still adds
                  if (dragged.current) setTimeout(() => { dragged.current = false; }, 0);
                }}
                onPointerCancel={e => onCarry("cancel", it, s, e)}
                onClick={() => { if (dragged.current) { dragged.current = false; return; } onAdd(it, s); }}
                className={`flex flex-col p-2 text-left md:cursor-grab ${many ? "pb-1" : ""}`}>
                <span className="relative grid h-14 w-full place-items-center rounded-lg bg-page px-1.5 py-1">
                  <PieceIcon kind={it.kind} w={s.w} d={s.d} />
                  <span className="absolute right-1 top-1 grid h-5 w-5 place-items-center rounded-full bg-surface text-ink ring-1 ring-inset ring-line" aria-hidden="true">
                    <PlusIcon size={12} />
                  </span>
                </span>
                <span className="mt-1.5 text-[13.5px] font-bold leading-tight">{it.title}</span>
                <span className="num text-[12.5px] text-muted">{sizeText(it.kind, s)}</span>
              </button>
              {many && (
                <select aria-label={`${it.title} size`} value={i} onChange={e => setPick({ ...pick, [it.key]: Number(e.target.value) })}
                  className="mx-2 mb-2 h-8 min-w-0 rounded-lg bg-page px-1.5 text-[12.5px] font-semibold text-ink outline-none ring-1 ring-inset ring-line focus:ring-ink">
                  {it.sizes.map((z, j) => (
                    <option key={j} value={j}>{z.label}</option>
                  ))}
                </select>
              )}
            </li>
          );
        })}
      </ul>
    </div>
  );
}
