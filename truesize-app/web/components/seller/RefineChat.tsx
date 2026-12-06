"use client";
import Link from "next/link";
import { SHOWCASE } from "@/lib/showcase-mode";
import { useParams } from "next/navigation";
import { useEffect, useRef, useState, type ClipboardEvent, type DragEvent } from "react";
import { getJson, send, useApi, type JobInfo, type SellerProduct } from "@/lib/api";
import { cm } from "@/lib/format";
import ModelStage, { type Pick } from "../ModelStage";
import { ChevronIcon } from "../icons";
import BeforeAfter from "./BeforeAfter";
import SidePhotos from "./SidePhotos";
import { LoadState, Notice } from "./Steps";

export type RefineTurn = {
  id: number; role: "seller" | "agent"; text: string; job_id: number | null; point: unknown; images: string[]; at: string;
};
export type RefineVersion = {
  job_id: number; kind: string; label: string; by: string | null; seller_words: string | null; parent_job_id: number | null;
  mean_iou: number | null; score: number | null; current: boolean; created_at: string; script_url: string | null;
  renders: Record<string, string>;
};
export type RefineState = {
  turns: RefineTurn[]; versions: RefineVersion[]; status: string; job: JobInfo | null;
  agent_mode: "live" | "mock"; worker_online: boolean;
};
type Reply = RefineState & { reply: string; tool: string; ok: boolean; job_id: number | null };
type Attachment = { file: File; url: string };

const IDEAS = ["The base should be flat", "Delete this", "Make this stand out 1 mm", "This side is lighter in real life", "The logo is blurry"];
const MAX_PHOTOS = 4;

function imagesIn(list: DataTransferItemList | FileList | null | undefined): File[] {
  const out: File[] = [];
  if (!list) return out;
  for (let i = 0; i < list.length; i++) {
    const x = list[i];
    const f = x instanceof File ? x : x.kind === "file" ? x.getAsFile() : null;
    if (f && f.type.startsWith("image/")) out.push(f);
  }
  return out;
}

/** The line under a change's bubble: which version it made and where it stands. One bubble per change, so the
 *  seller reads the chat in order: working, then ready to compare, then on the listing once kept. */
function ChangeStatus({ jobId, versions, job, latest, onCompare }: {
  jobId: number; versions: RefineVersion[]; job: JobInfo | null; latest: boolean; onCompare: () => void;
}) {
  const i = versions.findIndex(v => v.job_id === jobId);
  const v = versions[i];
  // a version the one on the listing was built from was kept, then improved: not "not kept"
  const builtOn = new Set<number>();
  for (let c = versions.find(x => x.current)?.parent_job_id; c != null && !builtOn.has(c);
       c = versions.find(x => x.job_id === c)?.parent_job_id) builtOn.add(c);
  if (!v) {
    if (job?.id !== jobId) return null;  // not offered or did not finish: the words above say why
    return (
      <p className="mt-2 flex items-center gap-2 text-xs font-semibold text-muted">
        <span aria-hidden className="inline-block h-3 w-3 animate-spin rounded-full border-2 border-brand border-t-transparent" />
        Working on it… {job.progress}%
      </p>
    );
  }
  return (
    <div className="mt-2 space-y-1.5">
      <div className="flex flex-wrap items-center gap-2 text-xs">
        <span className="font-semibold text-muted">Version {i + 1}</span>
        {v.current
          ? <span className="rounded-full bg-ok-soft px-2 py-0.5 font-semibold text-ok">On your listing</span>
          : latest
            ? <span className="rounded-full bg-white px-2 py-0.5 font-semibold text-brand">Ready to compare</span>
            : builtOn.has(v.job_id)
              ? <span className="rounded-full bg-white px-2 py-0.5 text-muted">Kept, then improved</span>
              : <span className="rounded-full bg-white px-2 py-0.5 text-muted">Not kept</span>}
      </div>
      {v.parent_job_id && (
        <button onClick={onCompare}
          className="flex items-center gap-2 rounded-lg border border-brand bg-white px-3 py-1.5 text-xs font-bold text-brand hover:bg-brand-soft">
          <span aria-hidden className="inline-block h-2.5 w-2.5 rounded-sm bg-[#ff6e1e]" />See before and after in 3D
        </button>
      )}
      {!v.current && latest && <p className="text-[11px] text-muted">Your listing changes only when you click Keep this change.</p>}
    </div>
  );
}

/** The refine chat as its own page: a big model to tap on, a chat like ChatGPT or Claude where photos can be
 *  pasted, dropped or picked, and the versions. Every change is checked against the original photos; the size
 *  is locked. */
export default function RefineStudio() {
  const { id } = useParams<{ id: string }>();
  const product = useApi<SellerProduct>(`/api/seller/products/${id}`);
  const url = `/api/seller/products/${id}/refine`;
  const chat = useApi<RefineState>(url);
  const [fresh, setFresh] = useState<SellerProduct | null>(null);
  const [state, setState] = useState<RefineState | null>(null);
  const [pick, setPick] = useState<Pick | null>(null);
  const [radiusMm, setRadiusMm] = useState(10);
  const [text, setText] = useState("");
  const [files, setFiles] = useState<Attachment[]>([]);
  const [dragging, setDragging] = useState(false);
  const [busy, setBusy] = useState(false);
  const [failure, setFailure] = useState<string | null>(null);
  const [compare, setCompare] = useState<number | null>(null);
  // the newest reply types out a few letters at a time, like a chat assistant writing it
  const [typing, setTyping] = useState<{ id: number; n: number } | null>(null);
  const list = useRef<HTMLDivElement>(null);
  const box = useRef<HTMLTextAreaElement>(null);
  const picker = useRef<HTMLInputElement>(null);
  const p = fresh ?? product.data;
  const s = state ?? chat.data;
  const running = s?.status === "generating";

  const refreshProduct = async () => {
    try { setFresh(await getJson<SellerProduct>(`/api/seller/products/${id}`)); } catch { product.reload(); }
  };
  const cb = useRef(refreshProduct);
  useEffect(() => { cb.current = refreshProduct; });

  // while a Colab job runs, look again every 5 seconds; show the new version when it is ready
  useEffect(() => {
    if (!running) return;
    const t = setInterval(async () => {
      try {
        const next = await getJson<RefineState>(url);
        setState(next);
        if (next.status !== "generating") cb.current();
      } catch { /* the next tick tries again */ }
    }, 5000);
    return () => clearInterval(t);
  }, [running, url]);

  useEffect(() => { list.current?.scrollTo({ top: list.current.scrollHeight, behavior: "smooth" }); }, [s?.turns.length, busy, typing?.n]);

  const typingLen = typing ? s?.turns.find(t => t.id === typing.id)?.text.length ?? 0 : 0;
  useEffect(() => {
    if (!typing) return;
    const t = setTimeout(() => setTyping(typing.n >= typingLen ? null : { id: typing.id, n: typing.n + 3 }), 16);
    return () => clearTimeout(t);
  }, [typing, typingLen]);

  // the text box grows with the message, up to about eight lines
  useEffect(() => {
    const t = box.current;
    if (!t) return;
    t.style.height = "auto";
    t.style.height = `${Math.min(t.scrollHeight, 200)}px`;
  }, [text]);

  // free the previews when the page closes
  const filesRef = useRef(files);
  useEffect(() => { filesRef.current = files; });
  useEffect(() => () => filesRef.current.forEach(a => URL.revokeObjectURL(a.url)), []);

  const add = (incoming: File[]) => {
    if (SHOWCASE) return;
    if (!incoming.length) return;
    setFailure(null);
    setFiles(cur => {
      const room = MAX_PHOTOS - cur.length;
      if (incoming.length > room) setFailure(`You can send up to ${MAX_PHOTOS} photos in one message.`);
      return [...cur, ...incoming.slice(0, Math.max(0, room)).map(file => ({ file, url: URL.createObjectURL(file) }))];
    });
  };
  const remove = (i: number) => setFiles(cur => {
    URL.revokeObjectURL(cur[i].url);
    return cur.filter((_, j) => j !== i);
  });

  const onPaste = (e: ClipboardEvent) => {
    const imgs = imagesIn(e.clipboardData?.items);
    if (imgs.length) { e.preventDefault(); add(imgs); }  // pasted text still goes into the box as usual
  };
  const onDrop = (e: DragEvent) => {
    e.preventDefault(); setDragging(false);
    add(imagesIn(e.dataTransfer?.files));
  };

  const submit = async (message: string) => {
    if ((!message.trim() && !files.length) || busy || running) return;
    setBusy(true); setFailure(null);
    const body = new FormData();
    body.set("message", message.trim());
    body.set("radius_mm", String(radiusMm));
    if (pick) {
      body.set("point", JSON.stringify(pick.position));
      body.set("normal", JSON.stringify(pick.normal));
    }
    files.forEach(a => body.append("detail_photos", a.file, a.file.name || "pasted.png"));
    try {
      const r = await send<Reply>("POST", url, body);
      setState(r); setText("");
      const reply = [...r.turns].reverse().find(t => t.role === "agent");
      if (reply && !s?.turns.some(t => t.id === reply.id)) setTyping({ id: reply.id, n: 0 });
      files.forEach(a => URL.revokeObjectURL(a.url)); setFiles([]);
      if (r.ok) { setPick(null); await refreshProduct(); }
    } catch (e) { setFailure((e as Error).message); }
    setBusy(false);
    box.current?.focus();
  };

  const use = async (jobId: number) => {
    setBusy(true); setFailure(null);
    try { setState(await send<RefineState>("POST", `/api/seller/products/${id}/versions/${jobId}/use`)); await refreshProduct(); }
    catch (e) { setFailure((e as Error).message); }
    setBusy(false);
  };

  if (!p) return <LoadState loading={product.loading} error={product.error} onRetry={product.reload} />;
  const m = p.model;
  const versions = s?.versions ?? [];
  const canSend = (!!text.trim() || files.length > 0) && !busy && !running;
  // only the newest change waits for the seller; older ones they passed over read "Not kept"
  const lastChange = [...(s?.turns ?? [])].reverse()
    .find(t => t.role === "agent" && t.job_id && versions.some(v => v.job_id === t.job_id))?.job_id ?? null;

  return (
    <div className="mx-auto max-w-7xl space-y-3 px-3 py-4 sm:px-4">
      <div className="flex items-center gap-1 text-xs text-muted">
        <Link href="/seller" className="hover:text-brand">My products</Link><ChevronIcon size={12} />
        <Link href={`/seller/${p.id}/review`} className="truncate hover:text-brand">{p.title}</Link><ChevronIcon size={12} />
        <span className="text-ink">Fix with AI</span>
      </div>
      <div className="flex flex-wrap items-end justify-between gap-2">
        <div>
          <h1 className="text-lg font-bold">Fix the model with AI</h1>
          <p className="text-sm text-muted">Tap the part that is wrong, say what to change, and add close-up photos if they help. Every change is checked against your photos; the size stays as you entered it.</p>
        </div>
        <Link href={`/seller/${p.id}/review`} className="grid h-10 place-items-center rounded-lg border border-line bg-white px-4 text-sm font-semibold hover:border-brand hover:text-brand">Back to review</Link>
      </div>

      {!m ? (
        <Notice tone="info">There is no 3D model to change yet. <Link href={`/seller/${p.id}/generate`} className="font-semibold underline">Generate it first</Link>.</Notice>
      ) : (
        <div className="grid gap-3 lg:grid-cols-[minmax(0,1.1fr)_minmax(0,1fr)]">
          {/* the model: tap to mark the spot */}
          <section className="space-y-3 lg:sticky lg:top-24 lg:self-start">
            <div className="rounded-sm bg-white p-3 shadow-sm">
              <div className="relative aspect-square overflow-hidden rounded-sm bg-page lg:aspect-auto lg:h-[min(62vh,640px)]">
                <ModelStage key={m.glb_url} src={m.glb_url} iosSrc={m.usdz_url} alt={`3D model of ${p.title}`}
                  onPick={running ? undefined : setPick} marker={pick} markerMm={radiusMm} />
              </div>
              <div className={`mt-3 rounded-lg border px-3 py-2 text-sm ${pick ? "border-brand bg-brand-soft" : "border-dashed border-line"}`}>
                {pick ? (
                  <div className="flex flex-wrap items-center gap-3">
                    <span className="font-semibold text-brand">Spot marked</span>
                    <label className="flex flex-1 items-center gap-2 text-xs text-muted">
                      Area about {radiusMm} mm
                      <input type="range" min={3} max={60} step={1} value={radiusMm} onChange={e => setRadiusMm(Number(e.target.value))}
                        className="min-w-24 flex-1 accent-[#ee4d2d]" aria-label="Size of the marked area in millimetres" />
                    </label>
                    <button onClick={() => setPick(null)} className="text-xs font-semibold text-info underline">Clear</button>
                  </div>
                ) : (
                  <span className="text-muted">No spot marked. Tap the model to mark the part you mean; it stops turning while you do. Some fixes, like a flat base, need no spot.</span>
                )}
              </div>
              <p className="mt-2 text-xs text-muted">Size, locked: {cm(m.length_mm)} × {cm(m.width_mm)} × {cm(m.height_mm)}. Change it in <Link href={`/seller/${p.id}/edit`} className="underline">details</Link>.</p>
            </div>

            {versions.length > 1 && (
              <div className="rounded-sm bg-white p-4 shadow-sm">
                <h2 className="text-sm font-bold">Versions</h2>
                <ul className="mt-1 divide-y divide-line">
                  {versions.map((v, i) => (
                    <li key={v.job_id} className="flex items-center gap-3 py-2 text-sm">
                      <span className="w-5 text-xs text-muted">{i + 1}</span>
                      <div className="min-w-0 flex-1">
                        <p className="font-semibold">{v.label}</p>
                        <p className="truncate text-xs text-muted">
                          {v.seller_words ? `“${v.seller_words}”` : v.by === "qa_agent" ? "By the quality check" : ""}
                          {v.mean_iou != null ? ` · outline match ${Math.round(v.mean_iou * 100)}%` : ""}
                        </p>
                      </div>
                      {v.parent_job_id && <button onClick={() => setCompare(v.job_id)} className="text-xs text-info underline">Compare</button>}
                      {v.script_url && <a href={v.script_url} target="_blank" rel="noreferrer" className="text-xs text-info underline">Script</a>}
                      {v.current ? <span className="rounded-full bg-ok-soft px-2 py-0.5 text-xs font-semibold text-ok">Shown</span>
                        : <button onClick={() => use(v.job_id)} disabled={busy || running} className="h-8 rounded-lg border border-line px-3 text-xs font-semibold hover:border-brand hover:text-brand disabled:opacity-50">Use this</button>}
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </section>

          <div className="space-y-3">
          {/* the chat */}
          <section
            onDragEnter={e => { if (!SHOWCASE && (imagesIn(e.dataTransfer?.items).length || e.dataTransfer?.types.includes("Files"))) { e.preventDefault(); setDragging(true); } }}
            onDragOver={e => { if (dragging) e.preventDefault(); }}
            onDragLeave={e => { if (e.currentTarget === e.target) setDragging(false); }}
            onDrop={SHOWCASE ? undefined : onDrop}
            className="relative flex min-h-[70vh] flex-col rounded-sm bg-white shadow-sm lg:h-[calc(100vh-8rem)]">
            <div className="flex items-center justify-between border-b border-line px-4 py-3">
              <h2 className="text-sm font-bold">Chat</h2>
              {s && <span className="rounded-full bg-page px-2 py-0.5 text-[11px] text-muted">{SHOWCASE ? "Recorded demo" : s.agent_mode === "live" ? "GPT" : "Mock agent: no key needed"}</span>}
            </div>

            <div ref={list} className="flex-1 space-y-3 overflow-y-auto px-4 py-4" aria-live="polite">
              {!s?.turns.length && (
                <div className="mx-auto max-w-md py-8 text-center">
                  <p className="font-semibold">What looks wrong?</p>
                  <p className="mt-1 text-sm text-muted">Describe it in your own words. You can paste a photo (Ctrl+V), drop one here, or use the photo button.</p>
                  <div className="mt-4 flex flex-wrap justify-center gap-2">
                    {IDEAS.map(i => (
                      <button key={i} onClick={() => { setText(i); box.current?.focus(); }} className="rounded-full border border-line px-3 py-1 text-xs hover:border-brand hover:text-brand">{i}</button>
                    ))}
                  </div>
                </div>
              )}
              {(s?.turns ?? []).map(t => (
                <div key={t.id} className={`flex flex-col ${t.role === "seller" ? "items-end" : "items-start"}`}>
                  {t.images?.length > 0 && (
                    <div className="mb-1 flex max-w-[85%] flex-wrap justify-end gap-1">
                      {t.images.map(u => (
                        <a key={u} href={u} target="_blank" rel="noreferrer">
                          {/* eslint-disable-next-line @next/next/no-img-element */}
                          <img src={u} alt="Close-up photo you sent" className="h-28 w-28 rounded-xl border border-line object-cover" />
                        </a>
                      ))}
                    </div>
                  )}
                  <div className={`max-w-[85%] whitespace-pre-line rounded-2xl px-3 py-2 text-sm ${t.role === "seller" ? "bg-brand text-white" : "bg-page"}`}>
                    {typing?.id === t.id ? <>{t.text.slice(0, typing.n)}<span aria-hidden className="ml-0.5 inline-block h-3.5 w-1.5 animate-pulse bg-ink/60 align-middle" /></> : t.text}
                    {t.role === "agent" && t.job_id && typing?.id !== t.id && (
                      <ChangeStatus jobId={t.job_id} versions={versions} job={running ? s?.job ?? null : null} latest={t.job_id === lastChange}
                        onCompare={() => setCompare(t.job_id)} />
                    )}
                  </div>
                  {t.role === "seller" && !!t.point && <span className="mt-0.5 text-[11px] text-muted">with a marked spot</span>}
                </div>
              ))}
              {busy && (
                <div className="flex">
                  <span className="flex items-center gap-1 rounded-2xl bg-page px-3 py-3" aria-label="Working on it">
                    {[0, 150, 300].map(d => <span key={d} className="h-2 w-2 animate-bounce rounded-full bg-muted/70" style={{ animationDelay: `${d}ms` }} />)}
                  </span>
                </div>
              )}
              {running && !s?.worker_online && (
                <Notice tone="info">The 3D generator is offline. The change waits until it is back; your listing stays as it is.</Notice>
              )}

              </div>

            {/* the message box, like ChatGPT or Claude */}
            <div className="border-t border-line p-3">
              {failure && <div className="mb-2"><Notice tone="error">{failure}</Notice></div>}
              <div className="rounded-2xl border border-line bg-white focus-within:border-brand">
                {files.length > 0 && (
                  <div className="flex flex-wrap gap-2 px-3 pt-3">
                    {files.map((a, i) => (
                      <div key={a.url} className="relative">
                        {/* eslint-disable-next-line @next/next/no-img-element */}
                        <img src={a.url} alt={`Photo ${i + 1} to send`} className="h-16 w-16 rounded-lg border border-line object-cover" />
                        <button onClick={() => remove(i)} aria-label={`Remove photo ${i + 1}`}
                          className="absolute -right-1.5 -top-1.5 grid h-5 w-5 place-items-center rounded-full bg-ink text-xs text-white">×</button>
                      </div>
                    ))}
                  </div>
                )}
                <textarea ref={box} value={text} rows={2} maxLength={600}
                  onChange={e => setText(e.target.value)}
                  onPaste={SHOWCASE ? undefined : onPaste}
                  onKeyDown={e => { if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) { e.preventDefault(); submit(text); } }}
                  disabled={running}
                  placeholder={running ? "Wait for the current change to finish" : pick ? "What should change at the marked spot?" : SHOWCASE ? "Describe what looks wrong with the pitcher." : "Describe what looks wrong. Paste or drop photos here."}
                  className="block w-full resize-none bg-transparent px-3 py-3 text-sm outline-none disabled:opacity-60" />
                <div className="flex items-center justify-between gap-2 px-2 pb-2">
                  <div className="flex items-center gap-1">
                    {!SHOWCASE && <><button type="button" onClick={() => picker.current?.click()} disabled={files.length >= MAX_PHOTOS || running}
                      className="h-9 rounded-lg px-3 text-sm font-semibold text-muted hover:bg-page hover:text-ink disabled:opacity-40">+ Photo</button>
                    <input ref={picker} type="file" accept="image/*" multiple hidden
                      onChange={e => { add(imagesIn(e.target.files)); e.target.value = ""; }} />
                    </>}
                    <span className="hidden text-[11px] text-muted sm:inline">Enter to send · Shift+Enter for a new line {!SHOWCASE && " · Ctrl+V pastes a photo"}</span>
                  </div>
                  <button onClick={() => submit(text)} disabled={!canSend}
                    className="h-9 rounded-lg bg-brand px-4 text-sm font-bold text-white disabled:opacity-40">{busy ? "Working…" : "Send"}</button>
                </div>
              </div>
            </div>

            {dragging && (
              <div className="pointer-events-none absolute inset-2 grid place-items-center rounded-xl border-2 border-dashed border-brand bg-brand-soft/90 text-sm font-semibold text-brand">
                Drop photos to add them to your message
              </div>
            )}
          </section>

          {/* the seller's photos beside the model, to check a change against them */}
          {p.photos.some(x => x.url) && (
            <section className="rounded-sm bg-white p-4 shadow-sm">
              <h2 className="text-sm font-bold">Your photos beside the model</h2>
              <p className="mt-0.5 mb-3 text-xs text-muted">The model on your listing, seen from the side of each photo. Click one to see it large.</p>
              <SidePhotos photos={p.photos} renders={p.renders} iou={p.iou} compact />
            </section>
          )}
          </div>
        </div>
      )}
      {compare != null && (
        <BeforeAfter productId={p.id} jobId={compare} busy={busy} onClose={() => setCompare(null)}
          onUse={async jobId => { await use(jobId); setCompare(null); }} />
      )}
    </div>
  );
}
