"use client";
import { SHOWCASE, roomHref } from "@/lib/showcase-mode";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useCallback, useEffect, useMemo, useRef, useState, type PointerEvent, type ReactNode } from "react";
import {
  blankRoom, duplicateRoom, freeName, placeInRoom, removeRoom, sampleBedroom, saveRoom, setActiveRoom, standardRoom, STANDARD_ROOMS,
  takePending, updateRoom, useRooms, type Room,
} from "@/lib/room";
import { BagIcon, ChevronIcon, CopyIcon, EditIcon, MoreIcon, PlusIcon, TrashIcon } from "./icons";
import PlanUpload from "./PlanUpload";
import { RoomCardBody } from "./RoomCard";
import RoomPlan from "./RoomPlan";
import Sheet from "./Sheet";

const field = "h-12 w-full rounded-xl bg-surface px-3.5 text-[15px] outline-none ring-1 ring-inset ring-line focus:ring-ink";
const m = (cm: number) => (cm / 100).toFixed(2);
const OPEN = 96;  // how far a swiped card slides to show Delete, in px

type Previews = { sizes: Room[]; sample: Room };
type Menu = { room: Room; mode: "menu" | "rename" | "delete" } | null;

/** The rooms to start from: common Singapore and Malaysian sizes with a door and a window, your own size, or the
 *  sample bedroom. Shown on the page before the buyer has a room, and in the Add a room sheet after. */
function Templates({ previews, grid, onPick, onOwn }: {
  previews: Previews; grid: string; onPick: (room: Room) => void; onOwn: () => void;
}) {
  return (
    <div className="space-y-2.5">
      <div className={`grid gap-2.5 ${grid}`}>
        {STANDARD_ROOMS.map((s, i) => (
          <button key={s.key} onClick={() => onPick(standardRoom(s))}
            className="flex flex-col rounded-[14px] bg-surface p-2.5 text-left ring-1 ring-inset ring-card-line hover:ring-ink">
            <span className="grid h-28 w-full place-items-center rounded-[10px] bg-page p-1.5" aria-hidden="true">
              {/* 96 px tall at most, as wide as the room's shape needs */}
              <span className="block max-w-full" style={{ width: `${Math.round((96 * (s.w + 60)) / (s.d + 64))}px` }}>
                <RoomPlan room={previews.sizes[i]} readOnly label="" />
              </span>
            </span>
            <span className="mt-2 text-[14px] font-bold leading-tight">{s.name}</span>
            <span className="num text-[13px] text-ink/85">{m(s.w)} × {m(s.d)} m</span>
          </button>
        ))}
        <button onClick={onOwn}
          className="flex flex-col rounded-[14px] border-[1.5px] border-dashed border-line p-2.5 text-left hover:border-ink">
          <span className="grid h-28 w-full place-items-center rounded-[10px] bg-page text-ink" aria-hidden="true"><PlusIcon size={26} /></span>
          <span className="mt-2 text-[14px] font-bold leading-tight">Your own size</span>
          <span className="text-[13px] text-ink/85">Type it or upload a plan</span>
        </button>
      </div>
      <button onClick={() => onPick(sampleBedroom())}
        className="flex w-full items-center gap-3 rounded-[14px] bg-surface p-2.5 text-left ring-1 ring-inset ring-card-line hover:ring-ink">
        <span className="w-20 shrink-0 rounded-[10px] bg-page p-1" aria-hidden="true"><RoomPlan room={previews.sample} readOnly label="" /></span>
        <span className="min-w-0 flex-1">
          <span className="block text-[14px] font-bold">Sample bedroom</span>
          <span className="block text-[13px] text-muted">3.00 × 3.60 m – with a bed and a wardrobe</span>
        </span>
      </button>
    </div>
  );
}

/** One saved room. A tap opens it; ⋯ has the other actions. On a touch screen a swipe to the left shows Delete,
 *  like a list on iPhone: a tap on the card then closes it again. */
function RoomRow({ room, open, onOpen, onShop, onMore, onDelete }: {
  room: Room; open: boolean; onOpen: (open: boolean) => void;
  /** shown on rooms the shop does not check */
  onShop?: () => void;
  onMore: () => void; onDelete: () => void;
}) {
  const [drag, setDrag] = useState<number | null>(null);
  const start = useRef<{ x: number; y: number; base: number; swipe: boolean | null } | null>(null);
  const swipedAt = useRef(0);
  const x = drag ?? (open ? -OPEN : 0);

  const down = (e: PointerEvent<HTMLDivElement>) => {
    if (e.pointerType === "mouse") return;  // a mouse uses ⋯
    start.current = { x: e.clientX, y: e.clientY, base: open ? -OPEN : 0, swipe: null };
  };
  const move = (e: PointerEvent<HTMLDivElement>) => {
    const s = start.current;
    if (!s) return;
    const dx = e.clientX - s.x, dy = e.clientY - s.y;
    if (s.swipe === null) {
      if (Math.abs(dx) < 8 && Math.abs(dy) < 8) return;
      s.swipe = Math.abs(dx) > Math.abs(dy);  // up and down scrolls the page
      if (s.swipe) try { e.currentTarget.setPointerCapture(e.pointerId); } catch {}
    }
    if (s.swipe) setDrag(Math.min(0, Math.max(-OPEN - 24, s.base + dx)));
  };
  const up = () => {
    const s = start.current;
    start.current = null;
    if (!s?.swipe) return;
    swipedAt.current = Date.now();
    onOpen((drag ?? s.base) < -OPEN / 2);
    setDrag(null);
  };

  return (
    <li className="relative overflow-hidden rounded-[14px]">
      {x < 0 && (
        <button type="button" onClick={onDelete} tabIndex={open ? 0 : -1}
          className="absolute inset-y-0 right-0 flex w-24 flex-col items-center justify-center gap-1 rounded-r-[14px] bg-bad text-[13px] font-bold text-white">
          <TrashIcon size={20} />Delete
        </button>
      )}
      <div
        onPointerDown={down} onPointerMove={move} onPointerUp={up} onPointerCancel={up}
        onClickCapture={e => {
          // the swipe was not a tap; and an open card closes before anything else
          if (Date.now() - swipedAt.current < 400 || open) { e.preventDefault(); e.stopPropagation(); if (open) onOpen(false); }
        }}
        style={x ? { transform: `translateX(${x}px)` } : undefined}
        className={`relative rounded-[14px] bg-surface ring-1 ring-inset ring-card-line [touch-action:pan-y] ${drag === null ? "transition-transform duration-200" : ""}`}
      >
        <div className="flex items-center">
          <Link href={roomHref(room.id)} className="flex min-w-0 flex-1 items-center gap-3 p-3">
            <RoomCardBody room={room} />
          </Link>
          <button type="button" onClick={onMore} aria-label={`More for ${room.name}`}
            className="mr-1.5 grid h-11 w-11 shrink-0 place-items-center rounded-xl text-muted hover:bg-page hover:text-ink">
            <MoreIcon size={20} />
          </button>
        </div>
        {onShop && (
          <div className="-mt-1 pb-3 pl-[120px] pr-3">
            <button type="button" onClick={onShop}
              className="inline-flex h-9 items-center gap-1.5 rounded-full bg-sunken px-3.5 text-[13px] font-semibold text-ink hover:bg-line">
              <BagIcon size={15} />Shop with this
            </button>
          </div>
        )}
      </div>
    </li>
  );
}

function MenuRow({ icon, label, danger, onClick }: { icon: ReactNode; label: string; danger?: boolean; onClick: () => void }) {
  return (
    <button type="button" onClick={onClick} className={`flex min-h-12 w-full items-center gap-3 py-2 text-left text-[15px] font-semibold ${danger ? "text-bad" : ""}`}>
      <span className={`grid h-8 w-8 shrink-0 place-items-center rounded-full ${danger ? "bg-bad/10" : "bg-sunken"}`}>{icon}</span>
      <span className="flex-1">{label}</span>
      {!danger && <ChevronIcon size={16} className="text-muted" />}
    </button>
  );
}

/** My room: the room the shop checks ("Shopping with"), the buyer's other rooms, and Add a room. Opening a room
 *  only shows it; "Shop with this" chooses the room the shop checks. Before the first room, the rooms to start from
 *  are on the page. A product the buyer tapped "Try it in my room" on before having a room is placed in the new one. */
export default function RoomList() {
  const router = useRouter();
  const adding = useSearchParams().get("add") === "1";  // came from "Try it in my room"
  const rooms = useRooms();
  const [add, setAdd] = useState<"pick" | "own" | null>(null);
  const [form, setForm] = useState({ name: "", w: "", d: "" });
  const [bad, setBad] = useState(false);
  const [menu, setMenu] = useState<Menu>(null);
  const [rename, setRename] = useState("");
  const [openRow, setOpenRow] = useState<string | null>(null);
  const [note, setNote] = useState<string | null>(null);
  const createBtn = useRef<HTMLButtonElement>(null);
  // what each choice looks like, drawn once (a click makes a fresh room with its own id)
  const previews = useMemo(() => ({ sizes: STANDARD_ROOMS.map(s => standardRoom(s)), sample: sampleBedroom() }), []);
  const closeAdd = useCallback(() => { setAdd(null); setBad(false); }, []);
  const closeMenu = useCallback(() => setMenu(null), []);

  useEffect(() => {
    if (!note) return;
    const t = setTimeout(() => setNote(null), 2600);
    return () => clearTimeout(t);
  }, [note]);

  if (!rooms) return <div className="mx-auto max-w-4xl px-4 py-5"><div className="skeleton h-72 rounded-2xl" /></div>;
  const mine = rooms.rooms, current = rooms.current;
  const others = mine.filter(r => r.id !== current?.id);
  const inline = mine.length === 0 || adding;

  // a new room becomes the one the shop checks, and opens on its plan
  const create = (room: Room) => {
    const named = { ...room, name: freeName(mine, room.name) };
    saveRoom(named, true);
    const pending = adding ? takePending() : null;
    const item = pending ? placeInRoom(named.id, pending) : null;
    // from "Try it in my room", Back should not land on the make-a-room-first page again
    const to = roomHref(named.id, item);
    if (adding) router.replace(to); else router.push(to);
  };
  const makeOwn = () => {
    const w = Number(form.w), d = Number(form.d);
    if (!(w >= 50 && w <= 2000 && d >= 50 && d <= 2000)) { setBad(true); return; }
    create(blankRoom(form.name, Math.round(w), Math.round(d)));
  };
  const shopWith = (r: Room) => { setActiveRoom(r.id); setOpenRow(null); setNote(`The shop now checks ${r.name}.`); };
  const row = (r: Room) => (
    <RoomRow key={r.id} room={r} open={openRow === r.id} onOpen={o => setOpenRow(o ? r.id : null)}
      onShop={r.id === current?.id ? undefined : () => shopWith(r)}
      onMore={() => { setOpenRow(null); setMenu({ room: r, mode: "menu" }); }}
      onDelete={() => setMenu({ room: r, mode: "delete" })} />
  );

  return (
    <div className="mx-auto max-w-4xl space-y-6 px-4 py-5">
      <div>
        <h1 className="text-[28px] font-extrabold tracking-tight">My room</h1>
        <p className="mt-1 max-w-xl text-sm text-muted">
          {adding
            ? "Make a room first, and the product you picked goes straight onto its plan."
            : "Pick a room or draw your own, then shop knowing what fits."}
        </p>
      </div>

      {current && !adding && (
        <>
          <section aria-labelledby="shopping" className="space-y-2">
            <div>
              <h2 id="shopping" className="flex items-center gap-1.5 text-[17px] font-bold"><BagIcon size={18} />Shopping with</h2>
              <p className="text-[13px] text-muted">The shop checks every product against this room.</p>
            </div>
            <ul>{row(current)}</ul>
          </section>

          {others.length > 0 && (
            <section aria-labelledby="yours" className="space-y-2">
              <h2 id="yours" className="text-[17px] font-bold">Your rooms</h2>
              <ul className="space-y-2">{others.map(row)}</ul>
            </section>
          )}

          <button onClick={() => setAdd("pick")}
            className="flex h-14 w-full items-center justify-center gap-2 rounded-[14px] border-[1.5px] border-dashed border-line text-[15px] font-bold hover:border-ink">
            <PlusIcon size={20} />Add a room
          </button>
        </>
      )}

      {inline && (
        <section aria-labelledby="create" className="space-y-3">
          <div>
            <h2 id="create" className="text-[17px] font-bold">Create a room</h2>
            <p className="text-[13px] text-muted">An empty room with its door and window. Add your own furniture next.</p>
          </div>
          <Templates previews={previews} grid="grid-cols-2 sm:grid-cols-3 lg:grid-cols-5" onPick={create} onOwn={() => setAdd("own")} />
        </section>
      )}

      <Sheet open={!!add} onClose={closeAdd} title={add === "own" ? "Your own size" : "Add a room"}>
        {add === "pick" && (
          <>
            <p className="mb-3 text-sm text-muted">An empty room with its door and window. It opens on its plan.</p>
            <Templates previews={previews} grid="grid-cols-2" onPick={create} onOwn={() => setAdd("own")} />
          </>
        )}
        {add === "own" && (
          <div className="space-y-4">
            {SHOWCASE ? <p className="text-sm text-muted">Run TrueSize locally to read a floor plan image.</p> : <>
            <PlanUpload form={form} onPick={r => {
              // the buyer checks the size the AI read, in the same fields as a typed one
              setForm({ name: r.name, w: String(r.w), d: String(r.d) });
              setBad(false);
              requestAnimationFrame(() => createBtn.current?.scrollIntoView({ block: "nearest", behavior: "smooth" }));
            }} />
            <div className="flex items-center gap-3 text-[12px] font-semibold text-muted" aria-hidden="true">
              <span className="h-px flex-1 bg-line" />or type it<span className="h-px flex-1 bg-line" />
            </div>
            </>}
            <form onSubmit={e => { e.preventDefault(); makeOwn(); }} className="space-y-3">
              <div>
                <p className="text-sm text-muted">Measure wall to wall.</p>
                <p className="text-[12px] text-muted">Door, window and furniture can be added later.</p>
              </div>
              <div>
                <label htmlFor="room-name" className="mb-1 block text-[13px] font-semibold">Name</label>
                <input id="room-name" value={form.name} maxLength={40} placeholder="Bedroom" onChange={e => setForm({ ...form, name: e.target.value })} className={field} />
              </div>
              <div className="grid grid-cols-2 gap-2">
                {(["w", "d"] as const).map(k => (
                  <div key={k}>
                    <label htmlFor={`room-${k}`} className="mb-1 block text-[13px] font-semibold">{k === "w" ? "Width" : "Depth"} (cm)</label>
                    <input id={`room-${k}`} type="number" inputMode="decimal" min="50" max="2000" value={form[k]}
                      onChange={e => { setForm({ ...form, [k]: e.target.value }); setBad(false); }} className={`${field} num`} />
                  </div>
                ))}
              </div>
              {bad && <p role="alert" className="text-sm text-bad">Type a width and a depth between 50 and 2000 cm.</p>}
              <button ref={createBtn} type="submit" className="h-12 w-full rounded-xl bg-brand text-[15px] font-bold text-white hover:bg-brand-dark">Create room</button>
            </form>
          </div>
        )}
      </Sheet>

      <Sheet open={!!menu} onClose={closeMenu}
        title={!menu ? "" : menu.mode === "delete" ? `Delete ${menu.room.name}?` : menu.mode === "rename" ? "Rename room" : menu.room.name}>
        {menu?.mode === "menu" && (
          <div className="divide-y divide-rule">
            {menu.room.id !== current?.id && <MenuRow icon={<BagIcon size={17} />} label="Shop with this" onClick={() => { shopWith(menu.room); closeMenu(); }} />}
            <MenuRow icon={<EditIcon size={17} />} label="Rename" onClick={() => { setRename(menu.room.name); setMenu({ ...menu, mode: "rename" }); }} />
            <MenuRow icon={<CopyIcon size={17} />} label="Duplicate" onClick={() => {
              const copy = duplicateRoom(menu.room.id);
              closeMenu();
              if (copy) setNote(`${copy.name} added to your rooms.`);
            }} />
            <MenuRow icon={<TrashIcon size={17} />} label="Delete" danger onClick={() => setMenu({ ...menu, mode: "delete" })} />
          </div>
        )}
        {menu?.mode === "rename" && (
          <form className="space-y-3" onSubmit={e => {
            e.preventDefault();
            const name = rename.trim();
            if (name) updateRoom(menu.room.id, r => ({ ...r, name }));
            closeMenu();
          }}>
            <div>
              <label htmlFor="rename" className="mb-1 block text-[13px] font-semibold">Name</label>
              <input id="rename" value={rename} maxLength={40} autoFocus onChange={e => setRename(e.target.value)} className={field} />
            </div>
            <button type="submit" className="h-12 w-full rounded-xl bg-brand text-[15px] font-bold text-white hover:bg-brand-dark">Save</button>
          </form>
        )}
        {menu?.mode === "delete" && (
          <div className="space-y-3">
            <p className="text-sm text-muted">Its plan and furniture are removed from this browser. This can&apos;t be undone.</p>
            <div className="grid grid-cols-2 gap-2">
              <button type="button" onClick={closeMenu} className="h-12 rounded-xl text-[15px] font-semibold ring-1 ring-inset ring-line hover:ring-ink">Cancel</button>
              <button type="button" onClick={() => {
                const r = menu.room;
                removeRoom(r.id);
                setOpenRow(null);
                closeMenu();
                setNote(`${r.name} deleted.`);
              }} className="h-12 rounded-xl bg-bad text-[15px] font-bold text-white">Delete</button>
            </div>
          </div>
        )}
      </Sheet>

      <div aria-live="polite" className="pointer-events-none fixed inset-x-0 bottom-24 z-50 flex justify-center px-4 md:bottom-8">
        {note && !menu && !add && <span className="sheet-panel rounded-xl bg-ink px-4 py-2.5 text-sm font-semibold text-white shadow-float">{note}</span>}
      </div>
    </div>
  );
}
