"use client";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { getJson, send, useApi, type SellerColour, type SellerProduct } from "@/lib/api";
import Sheet from "../Sheet";
import ColourPicker, { Swatch } from "./ColourPicker";
import { Slot } from "./PhotoStep";
import { LoadState, Notice, SellerShell } from "./Steps";

/** Colour variants in the Seller Centre: add a colour (/seller/[id]/colours/new) and one colour's page
 *  (/seller/[id]/colours/[vid]) with its photos, its 3D job and its swatch. Each colour is its own 3D model,
 *  checked by the QA agent, and goes live only when the seller publishes it from the review page. */

const STATE: Record<SellerColour["status"], string> = {
  draft: "No 3D model yet", generating: "Building its 3D model", needs_action: "Needs your action",
  review: "Checked. Waits for you to publish it", ready: "Shown to buyers",
};

/** One line on where a colour stands, for the review page and the colour page. */
export function colourState(c: SellerColour, live: boolean) {
  if (c.simulated) return "Sample model from the test generator. It cannot be published";
  if (c.status === "ready" && !live) return "Goes live with the listing";
  return STATE[c.status] + (c.status === "needs_action" && c.reason ? `: ${c.reason}` : "");
}

const field = "h-11 w-full rounded-xl border border-line bg-surface px-3 text-sm outline-none focus:border-ink";

/** Name and swatch. Tapping a palette colour also fills an empty name. */
function NameAndColour({ id, name, hex, photoHex, onName, onHex }: {
  id: string; name: string; hex: string | null; photoHex?: string | null; onName: (v: string) => void; onHex: (v: string) => void;
}) {
  return (
    <div className="space-y-3">
      <div>
        <label htmlFor={`${id}-name`} className="mb-1 block text-sm font-semibold">Colour name</label>
        <input id={`${id}-name`} value={name} maxLength={60} onChange={e => onName(e.target.value)} className={field} placeholder="Example: Grey" />
      </div>
      <div>
        <p className="mb-1 text-sm font-semibold">Colour</p>
        <ColourPicker idPrefix={id} value={hex} photoHex={photoHex}
          onPick={(h, n) => { onHex(h); if (n && !name.trim()) onName(n); }} />
      </div>
    </div>
  );
}

export function AddColour() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const { data: p, error, loading, reload } = useApi<SellerProduct>(`/api/seller/products/${id}`);
  const [own, setOwn] = useState<{ name: string; hex: string | null } | null>(null);
  const [name, setName] = useState("");
  const [hex, setHex] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [failure, setFailure] = useState<string | null>(null);
  // the page stays alive while hidden (cacheComponents): forget this visit when the seller leaves, or the next
  // "Add a colour" opens with the last colour's name and a stuck "Saving…" button
  useEffect(() => () => { setOwn(null); setName(""); setHex(null); setBusy(false); setFailure(null); }, []);
  if (!p) return <LoadState loading={loading} error={error} onRetry={reload} />;

  const askOwn = !p.colour_name;  // the first colour has no name yet: buyers need one to tell the two apart
  const mine = own ?? { name: p.colour_name ?? "", hex: p.colour_hex };
  const next = async () => {
    if (askOwn && !mine.name.trim()) { setFailure("Name the colour in your current photos first, so buyers can tell the colours apart."); return; }
    if (!name.trim()) { setFailure("Enter a name for the new colour."); return; }
    setBusy(true); setFailure(null);
    try {
      if (askOwn) await send("PATCH", `/api/seller/products/${p.id}`, { colour_name: mine.name.trim(), colour_hex: mine.hex ?? "" });
      const d = await send<SellerProduct & { colour_id: number }>("POST", `/api/seller/products/${p.id}/colours`, { name: name.trim(), colour_hex: hex ?? "" });
      router.push(`/seller/${p.id}/colours/${d.colour_id}`);
    } catch (e) { setFailure((e as Error).message); setBusy(false); }
  };

  return (
    <SellerShell current="review" product={p} title="Add a colour"
      sub="You take 4 photos of the product in this colour. Its 3D model takes 10 to 25 minutes, and it goes live only when you publish it.">
      {failure && <Notice tone="error">{failure}</Notice>}
      {askOwn && (
        <section className="rounded-2xl bg-surface p-4 ring-1 ring-inset ring-card-line">
          <h2 className="text-[17px] font-bold">Your current photos</h2>
          <p className="mb-3 mt-1 text-sm text-muted">What colour is the product in the photos you already took?</p>
          <NameAndColour id="own" name={mine.name} hex={mine.hex} photoHex={p.photo_hex}
            onName={v => setOwn({ ...mine, name: v })} onHex={v => setOwn({ ...mine, hex: v })} />
        </section>
      )}
      <section className="rounded-2xl bg-surface p-4 ring-1 ring-inset ring-card-line">
        <h2 className="mb-3 text-sm font-bold">New colour</h2>
        <NameAndColour id="new" name={name} hex={hex} onName={setName} onHex={setHex} />
      </section>
      <div className="flex justify-end gap-3 pb-6">
        <Link href={`/seller/${p.id}/review`} className="grid h-11 place-items-center rounded-xl border border-line bg-surface px-5 text-sm font-semibold">Cancel</Link>
        <button onClick={next} disabled={busy} className="h-12 rounded-xl bg-brand px-6 text-sm font-bold text-white hover:bg-brand-dark disabled:opacity-60">
          {busy ? "Saving…" : "Next: take 4 photos"}
        </button>
      </div>
    </SellerShell>
  );
}

export function ColourPage() {
  const { id, vid } = useParams<{ id: string; vid: string }>();
  const router = useRouter();
  const url = `/api/seller/products/${id}`;
  const { data, error, loading, reload } = useApi<SellerProduct>(url);
  const [fresh, setFresh] = useState<SellerProduct | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [failure, setFailure] = useState<string | null>(null);
  const [editing, setEditing] = useState<{ name: string; hex: string | null } | null>(null);
  const [confirm, setConfirm] = useState(false);
  const p = fresh ?? data;
  const c = p?.colours.find(x => x.id === Number(vid)) ?? null;
  const active = !!c?.job?.active;

  // while its 3D model is being built: refresh every 3 s
  useEffect(() => {
    if (!active) return;
    const t = setInterval(() => { getJson<SellerProduct>(url).then(setFresh).catch(() => {}); }, 3000);
    return () => clearInterval(t);
  }, [active, url]);
  // the page stays alive while hidden (cacheComponents): forget this visit when the seller leaves
  useEffect(() => () => { setFresh(null); setEditing(null); setFailure(null); setBusy(null); setConfirm(false); }, []);

  if (!p) return <LoadState loading={loading} error={error} onRetry={reload} />;
  if (!c) {
    return (
      <SellerShell current="review" product={p} title="Colour not found">
        <Notice tone="error">This colour was removed. <Link href={`/seller/${p.id}/review`} className="font-semibold underline">Back to the review page</Link></Notice>
      </SellerShell>
    );
  }

  const base = `/api/seller/products/${p.id}/colours/${c.id}`;
  const act = async (name: string, method: "POST" | "PATCH" | "DELETE", path: string, body?: object) => {
    setBusy(name); setFailure(null);
    try { const d = await send<SellerProduct>(method, path, body); setFresh(d); setBusy(null); return d; }
    catch (e) { setFailure((e as Error).message); setBusy(null); return null; }
  };
  const save = async () => {
    if (!editing) return;
    if (!editing.name.trim()) { setFailure("Enter a name for the colour."); return; }
    if (await act("save", "PATCH", base, { name: editing.name.trim(), colour_hex: editing.hex ?? "" })) setEditing(null);
  };
  const remove = async () => {
    setConfirm(false);
    if (await act("remove", "DELETE", base)) router.push(`/seller/${p.id}/review`);
  };
  const live = p.status === "live";

  return (
    <SellerShell current="review" product={p} title={`Colour: ${c.name}`}
      sub="Take its 4 photos and build its 3D model. Then publish it from the review page.">
      {failure && <Notice tone="error">{failure}</Notice>}

      <section className="rounded-2xl bg-surface p-4 ring-1 ring-inset ring-card-line">
        {editing ? (
          <>
            <NameAndColour id="edit" name={editing.name} hex={editing.hex} photoHex={c.photo_hex}
              onName={v => setEditing({ ...editing, name: v })} onHex={v => setEditing({ ...editing, hex: v })} />
            <div className="mt-3 flex justify-end gap-2">
              <button onClick={() => setEditing(null)} className="h-11 rounded-xl border border-line px-4 text-sm font-semibold">Cancel</button>
              <button onClick={save} disabled={!!busy} className="h-12 rounded-xl bg-brand px-5 text-sm font-bold text-white disabled:opacity-50">
                {busy === "save" ? "Saving…" : "Save"}
              </button>
            </div>
          </>
        ) : (
          <div className="flex items-center gap-3">
            <Swatch hex={c.colour_hex} size={36} />
            <div className="min-w-0 flex-1">
              <p className="font-bold">{c.name} <span className="font-mono text-xs font-normal text-muted">{c.colour_hex?.toUpperCase()}</span></p>
              <p className="text-sm text-muted">{colourState(c, live)}</p>
            </div>
            <button onClick={() => setEditing({ name: c.name, hex: c.colour_hex })} className="h-11 rounded-xl border border-line px-4 text-sm font-semibold hover:border-ink">Edit</button>
          </div>
        )}
        {c.colour_differs && c.photo_hex && !editing && (
          <div className="mt-3 rounded-xl border border-line bg-sunken p-3 text-sm">
            <p className="font-semibold">This colour looks different from your photos.</p>
            <p className="mt-1 flex items-center gap-2 text-muted">
              You picked <Swatch hex={c.colour_hex} size={14} /><span className="font-mono">{c.colour_hex?.toUpperCase()}</span>
            </p>
            <p className="mt-1 flex items-center gap-2 text-muted">
              Your front photo shows <Swatch hex={c.photo_hex} size={14} /><span className="font-mono">{c.photo_hex.toUpperCase()}</span>
            </p>
            <p className="mt-1 text-muted">Buyers tap the swatch, but the 3D model takes its colour from the photos.</p>
            <button onClick={() => act("photo", "PATCH", base, { colour_hex: c.photo_hex })} disabled={!!busy}
              className="mt-2 h-11 rounded-xl border border-ink bg-surface px-4 text-sm font-semibold disabled:opacity-50">Use the photo colour</button>
          </div>
        )}
      </section>

      <section className="rounded-2xl bg-surface p-4 ring-1 ring-inset ring-card-line">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-[17px] font-bold">Four sides <span className="font-normal text-muted">(required)</span></h2>
          <Link href={`/seller/${p.id}/capture?colour=${c.id}`} className="grid h-12 place-items-center rounded-xl bg-brand px-4 text-sm font-bold text-white hover:bg-brand-dark">
            Open the camera
          </Link>
        </div>
        <p className="mt-1 text-sm text-muted">Same place, distance and height as your first photos. The camera shows guide lines from them.</p>
        <div className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-4">
          {c.photos.map(x => <Slot key={x.view} product={p} view={x.view} required url={x.thumb_url} check={x.check} onChange={setFresh} colour={c.id} />)}
        </div>
      </section>

      <section className="space-y-2 rounded-2xl bg-surface p-4 ring-1 ring-inset ring-card-line">
        {active && c.job ? (
          <>
            <p className="text-sm font-semibold">Building its 3D model · {c.job.progress}%</p>
            <div className="h-2 overflow-hidden rounded-full bg-page"><div className="h-full bg-brand" style={{ width: `${c.job.progress}%` }} /></div>
            <p className="text-xs text-muted">{p.worker_online ? "This takes 10 to 25 minutes. You can leave this page." : "The 3D generator is offline. The job waits in the queue."}</p>
            <button onClick={() => act("cancel", "POST", `${base}/cancel`)} disabled={!!busy} className="h-11 w-full rounded-xl border border-line text-sm font-semibold disabled:opacity-50">Cancel</button>
          </>
        ) : (
          <>
            {c.missing.length > 0 && <ul className="text-sm text-muted">{c.missing.map(m => <li key={m}>· {m}</li>)}</ul>}
            <button onClick={() => act("generate", "POST", `${base}/generate`)} disabled={!c.can_generate || !!busy}
              className="h-12 w-full rounded-xl bg-brand text-sm font-bold text-white hover:bg-brand-dark disabled:opacity-45">
              {busy === "generate" ? "Starting…" : c.glb_url ? "Build again with these photos" : "Build its 3D model"}
            </button>
            {c.status === "review" && !c.simulated && (
              <Link href={`/seller/${p.id}/review`} className="grid h-11 place-items-center rounded-xl border border-line text-sm font-semibold hover:border-ink">
                Publish it on the review page
              </Link>
            )}
          </>
        )}
      </section>

      <div className="flex flex-wrap items-center justify-between gap-3 pb-6">
        <Link href={`/seller/${p.id}/review`} className="text-sm font-semibold underline">Back to the review page</Link>
        <button onClick={() => setConfirm(true)} disabled={!!busy || active} className="text-sm font-semibold text-muted hover:text-ink disabled:opacity-50">Remove this colour</button>
      </div>

      <Sheet open={confirm} onClose={() => setConfirm(false)} title={`Remove ${c.name}?`}>
        <p className="text-sm text-muted">Its photos and 3D model are deleted, and buyers no longer see it. The listing and its other colours stay.</p>
        <div className="mt-4 flex justify-end gap-2">
          <button onClick={() => setConfirm(false)} className="h-11 rounded-xl border border-line px-4 text-sm font-semibold">Keep it</button>
          <button onClick={remove} className="h-12 rounded-xl bg-brand px-4 text-sm font-bold text-white">Remove colour</button>
        </div>
      </Sheet>
    </SellerShell>
  );
}
