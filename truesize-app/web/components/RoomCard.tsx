import { roomHref } from "@/lib/showcase-mode";
import Link from "next/link";
import type { Room } from "@/lib/room";
import { BagIcon, ChevronIcon } from "./icons";
import RoomPlan from "./RoomPlan";

/** Three steps make a room useful: its size, the gap to fill, and the furniture already in it. */
export function roomSteps(room: Room) {
  return [
    { label: "Size", done: room.w > 0 && room.d > 0 },
    { label: "Gap", done: !!room.gap },
    { label: "Furniture", done: room.furniture.some(f => f.kind !== "door" && f.kind !== "window") },
  ];
}

/** The plan, name, size and progress of a room: the inside of a room card. */
export function RoomCardBody({ room, active }: { room: Room; active?: boolean }) {
  const steps = roomSteps(room);
  const done = steps.filter(s => s.done).length;
  return (
    <>
      <span className="w-24 shrink-0 overflow-hidden rounded-[10px] bg-page p-1" aria-hidden="true">
        <RoomPlan room={room} readOnly label="" />
      </span>
      <span className="min-w-0 flex-1">
        <span className="flex items-center gap-2">
          <span className="truncate text-[15px] font-bold">{room.name}</span>
          {active && (
            <span title="The shop checks every product against this room" className="flex shrink-0 items-center gap-1 rounded-lg bg-ink px-1.5 py-0.5 text-[12px] font-semibold text-white">
              <BagIcon size={13} strokeWidth={2.2} />Active<span className="sr-only">: the shop checks fits against this room</span>
            </span>
          )}
        </span>
        <span className="num block text-[13px] text-muted">
          {(room.w / 100).toFixed(2)} × {(room.d / 100).toFixed(2)} m
          {room.gap && <span className="text-[11.5px]"> · {Math.round(room.gap.w * 10) / 10} cm gap</span>}
        </span>
        <span className="mt-2 flex gap-1" aria-label={`${done} of 3 steps done: ${steps.map(s => `${s.label} ${s.done ? "done" : "to do"}`).join(", ")}`}>
          {steps.map(s => <span key={s.label} className={`h-1.5 flex-1 rounded-full ${s.done ? "bg-ink" : "bg-sunken"}`} />)}
        </span>
        <span className="mt-1 block text-[11.5px] text-muted">{done === 3 ? "Ready" : `Next: add ${steps.find(s => !s.done)!.label.toLowerCase()}`}</span>
      </span>
    </>
  );
}

export default function RoomCard({ room, active }: { room: Room; active?: boolean }) {
  return (
    <Link href={roomHref(room.id)} className="flex items-center gap-3 rounded-[14px] bg-surface p-3 ring-1 ring-inset ring-card-line hover:ring-line">
      <RoomCardBody room={room} active={active} />
      <ChevronIcon size={18} className="shrink-0 text-muted" />
    </Link>
  );
}
