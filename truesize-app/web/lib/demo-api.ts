"use client";
/** Demo mode for the pitch: the backend calls for the product the presenter creates are answered here, from the
 *  recorded real run of the pitcher (tools/export_demo.py), so the real Seller Centre pages (upload, review, turn,
 *  refine chat, before and after, publish) show each result at once instead of after a 10-minute GPU job.
 *
 *  Only that one product is answered here, and only while demo mode is on. Its details are really saved; its
 *  photos, model and chat stay in this browser tab. Every model, picture, score and badge shown is a saved result
 *  of the real run, worked out with the backend's own rules. */
import demo from "@/public/demo/pitcher/demo.json";
import type { Badge, PhotoCheck, Product, SellerProduct } from "./api";
import { loadCatalogue } from "./showcase-catalogue";
import { LOCAL_ONLY, SHOWCASE, SHOWCASE_LISTING_ID } from "./showcase-mode";

const DEMO_KEY = "truesize-demo";
const RUN_KEY = "truesize-demo-run";
const BASE = "/demo/pitcher/";
const SIDES = ["front", "left", "back", "right"] as const;

type StageKey = "generated" | "turned" | "fixed";
type Stage = {
  job_id: number; turns: number; glb: string; badge: Badge; outline_match: number | null; iou: Record<string, number>;
  wl_error: number | null; hl_error: number | null; final_mm: number[]; renders: Record<string, string>;
};
const V = demo.versions as unknown as Record<StageKey, Stage>;
const BEFORE_JOB = V.generated.job_id, AFTER_JOB = V.fixed.job_id;

type Turn = { id: number; role: "seller" | "agent"; text: string; job_id: number | null; point: null; images: string[]; at: string };
type Run = {
  pid: number; listing?: SellerProduct; photos: Record<string, string>; built: boolean; turns: number; offered: boolean; fixed: boolean;
  status: "draft" | "review" | "live"; chat: Turn[]; events: { agent: string; decision: string; at: string }[];
};

const now = () => new Date().toISOString();
const on = () => typeof window !== "undefined" && (SHOWCASE || localStorage.getItem(DEMO_KEY) === "1");

function load(): Run | null {
  try { return JSON.parse(sessionStorage.getItem(RUN_KEY) || "null"); } catch { return null; }
}
function save(r: Run) {
  try { sessionStorage.setItem(RUN_KEY, JSON.stringify(r)); } catch { /* too big: kept in memory for this page */ }
  memory = r;
}
let memory: Run | null = null;
const run = (): Run | null => memory ?? (memory = load());

/** A product saved from the form in demo mode becomes the one the demo answers for. */
export function startDemoRun(pid: number) {
  save({ pid, photos: {}, built: false, turns: 0, offered: false, fixed: false, status: "draft", chat: [], events: [] });
}

/** The pitcher photos one click attaches: the four sides the recorded run was built from, plus the bottom. */
const DEMO_PHOTOS: Record<string, string> = {
  front: demo.photos.front, left: demo.photos.left, back: demo.photos.back, right: demo.photos.right, bottom: "photo_bottom.jpg",
};

/** True while demo mode answers for this listing, so its Photos step can offer "Attach demo photos". */
export function isDemoRun(pid: number): boolean {
  return on() && run()?.pid === pid;
}

/** Demo mode: attach all the pitcher photos at once, with no checks and no upload, so the pitch skips
 *  adding them one by one. Returns false when demo mode does not answer for this listing. */
export function attachDemoPhotos(pid: number): boolean {
  const r = run();
  if (!on() || !r || r.pid !== pid) return false;
  for (const [view, file] of Object.entries(DEMO_PHOTOS)) r.photos[view] = BASE + file;
  logEvent(r, "capture_copilot", "5 demo photos attached: front, left, back, right and bottom");
  save(r);
  return true;
}

const logEvent = (r: Run, agent: string, decision: string) => r.events.push({ agent, decision, at: now() });

/** The recorded stage on show: the model as generated until it is turned to face like the photos. */
function stage(r: Run): StageKey {
  if (r.turns % 4 !== V.turned.turns % 4) return "generated";
  return r.fixed ? "fixed" : "turned";
}

/** A photo as a small JPEG data URL, so four of them fit in the tab's storage. */
async function shrink(file: File, max = 1200): Promise<string> {
  const bmp = await createImageBitmap(file);
  const k = Math.min(1, max / Math.max(bmp.width, bmp.height));
  const c = document.createElement("canvas");
  c.width = Math.round(bmp.width * k); c.height = Math.round(bmp.height * k);
  c.getContext("2d")!.drawImage(bmp, 0, 0, c.width, c.height);
  return c.toDataURL("image/jpeg", 0.85);
}

const ok: PhotoCheck = { accept: true, issues: [], instruction: null, source: "rules", tilt_deg: null, tip: null };
type Json = Record<string, unknown>;

function overlay(base: SellerProduct, r: Run): SellerProduct {
  const photos = base.photos.map(ph => {
    const url = r.photos[ph.view];
    return url ? { ...ph, url, thumb_url: url, check: ok } : ph;
  });
  const four = SIDES.every(v => r.photos[v]);
  const out: SellerProduct = {
    ...base, photos,
    missing: four ? [] : base.missing, can_generate: four || base.can_generate,
    cover_url: r.photos.front ?? base.cover_url, rotate_steps: r.turns, agent_mode: SHOWCASE ? "mock" : "live",
    worker_online: true,  // the recorded run stands in for the GPU worker, so no "generator is offline" warning
  };
  if (!r.built) return out;
  const key = stage(r), s = V[key];
  const reason = key === "generated"
    ? "The size and shape are fine, but the model faces a different way from your photos: its front is your left photo. Turn it right a quarter so the sides line up; no new GPU job is needed."
    : r.fixed
      ? "The outline matches all 4 photos and the surface was painted again from them. Ready to publish."
      : "The outline matches all 4 photos now, so the size is checked. If the painting looks wrong next to your photos, fix it with AI.";
  return {
    ...out,
    status: r.status, job: null, simulated: false,
    badge: s.badge,
    model: { glb_url: BASE + s.glb, usdz_url: null, length_mm: s.final_mm[0], width_mm: s.final_mm[1], height_mm: s.final_mm[2] },
    renders: Object.fromEntries(Object.entries(s.renders).map(([v, f]) => [v, BASE + f])),
    iou: s.iou,
    edits: r.fixed ? ["Surface painted again"] : [],
    qa: {
      wl_error: s.wl_error, hl_error: s.hl_error, mean_iou: s.outline_match, decision: "review",
      summary: `Width-to-length was ${pctTxt(s.wl_error)} and height-to-length was ${pctTxt(s.hl_error)} off the stated size (limit 10%). The outline matched the photos by ${Math.round((s.outline_match ?? 0) * 100)}%.`,
      reason, source: "rules", action: null, tolerance: 0.1, min_iou: 0.8,
    },
  };
}
const pctTxt = (x: number | null) => (x == null ? "n/a" : `${x >= 0 ? "+" : "−"}${Math.abs(x * 100).toFixed(1)}%`);

function refineState(r: Run): Json {
  const versions: Json[] = [{
    job_id: BEFORE_JOB, kind: "generate", label: "Generated from your photos", by: null, seller_words: null,
    parent_job_id: null, mean_iou: V.turned.outline_match, score: null, current: !r.fixed, created_at: now(), script_url: null, renders: {},
  }];
  if (r.offered) {
    versions.push({
      job_id: AFTER_JOB, kind: "retexture", label: "Surface painted again", by: "seller",
      seller_words: r.chat.find(t => t.role === "seller")?.text ?? null, parent_job_id: BEFORE_JOB,
      mean_iou: V.fixed.outline_match, score: null, current: r.fixed, created_at: now(), script_url: null, renders: {},
    });
  }
  return { turns: r.chat, versions, status: r.status, job: null, agent_mode: SHOWCASE ? "mock" : "live", worker_online: false };
}

const AGENT_REPLY = (demo.chat.find(t => t.role === "agent")?.text) ?? "I'll paint the surface again from your 4 photos.";

async function real(url: string) {
  const res = await fetch(url, { cache: "no-store" });
  if (!res.ok) throw Object.assign(new Error(`The server answered ${res.status}`), { status: res.status });
  return res.json();
}

/** The demo publishes to this browser tab's shop. */
export function publishedDemo(): Product | null {
  if (!SHOWCASE || !on()) return null;
  const r = run();
  const listing = r?.listing;
  if (!r || !listing || r.status !== "live" || !r.built) return null;
  const p = overlay(listing, r);
  return {
    id: p.id, title: p.title, description: p.description, category: p.category, price: p.price,
    stock: p.stock, sold: 0, finish: p.finish, badge: p.badge, badge_info: null, cover_url: p.cover_url,
    stated_mm: [demo.product.size_mm.length, demo.product.size_mm.width, demo.product.size_mm.height],
    colour_name: p.colour_name, colour_hex: p.colour_hex, credit: null, model: p.model,
    photos: p.photos.flatMap(ph => ph.url ? [{ view: ph.view, url: ph.url, thumb_url: ph.thumb_url ?? ph.url }] : []),
    variants: [], qa: p.qa, edits: p.edits, size_check: null, measured_by: null, scan: null,
  };
}

async function showcaseListing(): Promise<SellerProduct> {
  const p = demo.product;
  return {
    id: SHOWCASE_LISTING_ID, title: p.title, category: p.category, price: p.price, stock: p.stock,
    description: p.description, finish: p.finish, length_mm: p.size_mm.length, width_mm: p.size_mm.width,
    height_mm: p.size_mm.height, size_source: "typed", colour_name: p.colour_name, colour_hex: p.colour_hex,
    photo_hex: null, colour_differs: false, status: "draft", badge: null, cover_url: null, rotate_steps: 0,
    photos: [...SIDES, "top", "bottom"].map(view => ({
      view, required: SIDES.some(side => side === view), url: null, thumb_url: null, check: null,
    })),
    missing: ["Attach the demo photos"], can_generate: false, job: null, worker_online: true, agent_mode: "mock",
    model: null, renders: {}, iou: {}, simulated: false, colours: [], qa: null, edits: [],
    options: (await loadCatalogue()).sellerOptions, size_check: null, scan: null,
  };
}

/** The answer for a demo call, or null to let the request go to the backend as usual. */
export async function demoAnswer(method: string, url: string, body?: unknown): Promise<unknown | null> {
  const out = await answer(method, url, body);
  // a copy, like a real response: the page must never hold the run's own lists
  return out === null ? null : structuredClone(out);
}

async function answer(method: string, url: string, body?: unknown): Promise<unknown | null> {
  if (!on()) return null;
  const path = url.split("?")[0];
  if (SHOWCASE && path === "/api/seller/options" && method === "GET") return (await loadCatalogue()).sellerOptions;
  if (SHOWCASE && path === "/api/seller/products" && method === "POST") {
    const listing = await showcaseListing();
    startDemoRun(listing.id);
    const current = run()!;
    save({ ...current, listing });
    return listing;
  }
  const r = run();
  if (SHOWCASE && path === "/api/seller/products" && method === "GET") {
    if (!r?.listing) return { items: [] };
    const p = overlay(r.listing, r);
    return { items: [{ ...p, has_3d: r.built, size_mm: [p.length_mm, p.width_mm, p.height_mm] }] };
  }
  if (!r) return null;

  // My products: the demo listing shows where it stands in the demo
  if (method === "GET" && path === "/api/seller/products") {
    const list = await real(url) as { items: Json[] };
    return { ...list, items: list.items.map(x => x.id !== r.pid ? x : {
      ...x, status: r.status, badge: r.built ? V[stage(r)].badge : null, has_3d: r.built, cover_url: r.photos.front ?? x.cover_url,
    }) };
  }

  const m = path.match(/^\/api\/seller\/products\/(\d+)(\/.*)?$/);
  if (!m || Number(m[1]) !== r.pid) return null;
  const rest = m[2] ?? "";
  const product = async () => {
    if (SHOWCASE && !r.listing) throw Object.assign(new Error("Start a demo listing from My products."), { status: 404 });
    return overlay(SHOWCASE ? r.listing! : await real(`/api/seller/products/${r.pid}`), r);
  };
  const log = (agent: string, decision: string) => logEvent(r, agent, decision);

  if (method === "GET" && rest === "") return product();
  if (SHOWCASE && method === "DELETE" && rest === "") {
    sessionStorage.removeItem(RUN_KEY);
    memory = null;
    return { ok: true };
  }

  if (method === "POST" && rest === "/photos" && body instanceof FormData && !body.get("colour")) {
    if (SHOWCASE) throw new Error(LOCAL_ONLY);
    const view = String(body.get("view")), file = body.get("file");
    if (file instanceof File) {
      r.photos[view] = await shrink(file);
      log("capture_copilot", `${view[0].toUpperCase()}${view.slice(1)} photo accepted`);
      save(r);
    }
    return product();
  }
  if (method === "DELETE" && rest.startsWith("/photos/")) {
    delete r.photos[rest.slice("/photos/".length)];
    save(r);
    return product();
  }
  if (method === "POST" && (rest === "/generate" || rest === "/regenerate")) {
    Object.assign(r, { built: true, turns: 0, offered: false, fixed: false, status: "review", chat: [] });
    log("pipeline", "3D model built from your 4 photos on the GPU worker (recorded run)");
    log("qa_agent", "Size fine; the model faces a different way from the photos. Turn it a quarter");
    save(r);
    return product();
  }
  if (method === "POST" && rest === "/orient") {
    const steps = Number((body as Json | undefined)?.steps ?? 1);
    r.turns = (((r.turns + steps) % 4) + 4) % 4;
    log("seller", `Turned the model ${steps > 0 ? "right" : "left"}`);
    if (stage(r) !== "generated") log("size_check", `Outline matches the photos (${Math.round((V[stage(r)].outline_match ?? 0) * 100)}%): size checked`);
    save(r);
    return product();
  }
  if (method === "POST" && rest === "/publish") {
    if (SHOWCASE && !r.built) throw new Error("Generate the demo model first.");
    r.status = "live"; log("seller", "Published by the seller"); save(r);
    return product();
  }
  if (method === "POST" && rest === "/unpublish") {
    r.status = "review"; save(r);
    return product();
  }
  if (method === "GET" && rest === "/timeline") {
    return { items: r.events.map((e, i) => ({ id: i + 1, ...e, detail: {}, tokens: 0, job_id: null })) };
  }
  if (method === "GET" && rest === "/refine") return refineState(r);
  if (method === "POST" && rest === "/refine" && body instanceof FormData) {
    const images: string[] = [];
    if (SHOWCASE && body.has("detail_photos")) throw new Error(LOCAL_ONLY);
    for (const f of body.getAll("detail_photos")) if (f instanceof File) images.push(await shrink(f, 800));
    const text = String(body.get("message") || "");
    await new Promise(res => setTimeout(res, 1000));  // a short "thinking" pause, then the reply types out
    const id = r.chat.length + 1;
    r.chat.push({ id, role: "seller", text, job_id: null, point: null, images, at: now() });
    r.chat.push({ id: id + 1, role: "agent", text: AGENT_REPLY, job_id: AFTER_JOB, point: null, images: [], at: now() });
    r.offered = true;
    log("refine_agent", "Paint the surface again from the 4 photos; shape and size stay locked");
    log("pipeline", "Surface painted again: ready to compare (recorded run)");
    save(r);
    return { ...refineState(r), reply: AGENT_REPLY, tool: "retexture", ok: true, job_id: AFTER_JOB };
  }
  const use = rest.match(/^\/versions\/(\d+)\/use$/);
  if (method === "POST" && use) {
    r.fixed = Number(use[1]) === AFTER_JOB;
    if (r.fixed && r.turns % 4 !== V.turned.turns % 4) r.turns = V.turned.turns;
    log("pipeline", `Version shown: ${r.fixed ? "Surface painted again" : "Generated from your photos"}`);
    save(r);
    return refineState(r);
  }
  if (method === "GET" && /^\/versions\/\d+\/compare$/.test(rest)) {
    const before = V.turned, after = V.fixed;
    return {
      change: { max_mm: 0, area_cm2: 0, removed_cm2: 0, texture_share: 1, whole: true, small: false,
        summary: "The surface was painted again from your 4 photos. The shape and the size did not change." },
      before: { job_id: BEFORE_JOB, glb_url: BASE + before.glb, highlight_url: null, label: "Generated from your photos", mean_iou: before.outline_match },
      after: { job_id: AFTER_JOB, glb_url: BASE + after.glb, highlight_url: null, label: "Surface painted again", mean_iou: after.outline_match },
      seller_words: r.chat.find(t => t.role === "seller")?.text ?? null,
      current_job_id: r.fixed ? AFTER_JOB : BEFORE_JOB,
    };
  }
  return null;
}
