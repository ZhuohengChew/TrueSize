"use client";
import { useRef, useState } from "react";
import { send, type PlanReading, type PlanRoom } from "@/lib/api";
import { CheckIcon, UploadIcon } from "./icons";

const m = (cm: number) => (cm / 100).toFixed(2);

/** Upload a floor plan, in the Your own size sheet. The AI reads the rooms and the sizes written on the plan; it
 *  never measures the drawing. A tap on a room fills in the form below it, where the buyer checks the size before
 *  making the room. The picture is not kept. Without a key the server answers with a practice plan, marked as one.
 *  A room is ticked while the form still holds its name and size, so an edited size is not shown as the plan's. */
export default function PlanUpload({ form, onPick }: {
  form: { name: string; w: string; d: string };
  onPick: (room: PlanRoom) => void;
}) {
  const file = useRef<HTMLInputElement>(null);
  const ask = useRef(0);  // only the latest upload's answer is shown
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [plan, setPlan] = useState<PlanReading | null>(null);
  const inForm = (r: PlanRoom) => form.name.trim() === r.name && Number(form.w) === r.w && Number(form.d) === r.d;

  const read = async (f?: File) => {
    if (!f) return;
    const n = ++ask.current;
    setBusy(true); setError(null); setPlan(null);
    const body = new FormData();
    body.append("plan", f);
    try {
      const r = await send<PlanReading>("POST", "/api/rooms/read-plan", body);
      if (n === ask.current) setPlan(r);
    } catch (e) {
      if (n === ask.current) setError((e as Error).message);
    } finally {
      if (n === ask.current) setBusy(false);
    }
  };

  const found = plan?.rooms ?? [];
  return (
    <div className="space-y-2.5">
      <button type="button" onClick={() => file.current?.click()} disabled={busy}
        className="flex h-12 w-full items-center justify-center gap-2 rounded-xl bg-surface text-[15px] font-bold ring-1 ring-inset ring-line hover:ring-ink disabled:opacity-60">
        <UploadIcon size={19} />{busy ? "Reading your plan…" : plan ? "Upload another plan" : "Upload a floor plan"}
      </button>
      <input ref={file} type="file" accept="image/*" hidden aria-label="Floor plan picture"
        onChange={e => { read(e.target.files?.[0]); e.target.value = ""; }} />
      {!plan && !busy && !error && (
        <p className="text-[12px] text-muted">A photo or screenshot of your plan. AI reads the room sizes written on it. The picture isn&apos;t kept.</p>
      )}

      {busy && (
        <div className="space-y-2" aria-hidden="true">
          <div className="skeleton h-14 rounded-xl" />
          <div className="skeleton h-14 rounded-xl" />
        </div>
      )}
      {error && <p role="alert" className="text-sm text-bad">{error}</p>}

      {plan && (
        <div className="space-y-2" aria-live="polite">
          {plan.practice && plan.note && (
            <p className="rounded-xl bg-sunken px-3 py-2 text-[12.5px]"><b className="font-bold">Practice result.</b> {plan.note}</p>
          )}
          {found.length > 0 ? (
            <>
              <p className="text-[13px] font-semibold">Rooms on your plan <span className="font-normal text-muted">· tap one, then check its size below</span></p>
              <ul className="space-y-1.5">
                {found.map((r, i) => (
                  <li key={i}>
                    <button type="button" aria-pressed={inForm(r)} onClick={() => onPick(r)}
                      className={`flex w-full items-center gap-3 rounded-xl px-3 py-2 text-left ring-inset hover:ring-ink ${inForm(r) ? "bg-surface ring-2 ring-ink" : "bg-surface ring-1 ring-line"}`}>
                      <span className="min-w-0 flex-1">
                        <span className="block truncate text-[14px] font-bold">{r.name}</span>
                        <span className="block text-[11.5px] text-muted">On the plan: <span className="num">{r.written}</span></span>
                      </span>
                      <span className="num shrink-0 text-[13px]">{m(r.w)} × {m(r.d)} m</span>
                      {inForm(r) && <CheckIcon size={18} className="shrink-0 text-ok-text" />}
                    </button>
                  </li>
                ))}
              </ul>
            </>
          ) : (
            <p className="text-sm text-muted">
              {plan.not_a_plan ? "This doesn't look like a floor plan." : "No room sizes could be read from this plan."} Type the size below.
            </p>
          )}
          {plan.unsized.length > 0 && (
            <p className="text-[12px] text-muted">Couldn&apos;t read a size for {plan.unsized.join(", ")}. Type it below.</p>
          )}
          {!plan.practice && plan.note && <p className="text-[12px] text-muted">{plan.note}</p>}
        </div>
      )}
    </div>
  );
}
