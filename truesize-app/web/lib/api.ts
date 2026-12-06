"use client";
import { useCallback, useEffect, useState } from "react";
import { demoAnswer } from "./demo-api";
import { showcaseAnswer } from "./showcase-api";
import { LOCAL_ONLY, SHOWCASE } from "./showcase-mode";

export type Badge = "verified" | "corrected" | "stated";

export type ProductCard = {
  id: number; title: string; category: string; price: number; sold: number;
  cover_url: string | null; badge: Badge | null; has_3d: boolean;
  size_mm: [number, number, number] | null;
};

export type ModelInfo = {
  glb_url: string; usdz_url: string | null;
  length_mm: number; width_mm: number; height_mm: number;
};

export type ProductPhoto = { view: string; url: string; thumb_url: string };

/** The seller's optional size photo (api/app/size_check.py): a card or A4 sheet on the floor measured the width
 *  where the product meets the floor. side: the typed floor side it was compared with; match: within tolerance.
 *  side, typed_mm, diff and match are null when no floor size is typed. */
export type SizeCheck = {
  ref: "card" | "a4"; measured_mm: number;
  side: "length" | "width" | null; typed_mm: number | null; diff: number | null; match: boolean | null;
  tolerance: number;
};
/** The seller's copy also has the blurred photo and the points that were marked on it (0 to 1). */
export type SellerSizeCheck = SizeCheck & {
  url: string; thumb_url: string; corners: [number, number][]; ends: [number, number][];
};
/** The seller's 3D scan (api/app/scan.py): a LiDAR scan from the TrueSize Scan iPhone app, kept at the size it measured.
 *  [L, W, H] in mm, the longer floor side first. typed_mm, diff and match are null when no full size is typed. */
export type ScanInfo = {
  scan_mm: [number, number, number]; typed_mm: [number, number, number] | null; match: boolean | null; tolerance: number;
};
export type SellerScan = ScanInfo & { diff: [number, number, number] | null; app: string | null };
export type QaInfo = {
  wl_error: number | null; hl_error: number | null; mean_iou: number | null;
  decision: string; summary: string; tolerance: number; min_iou: number;
};

/** A colour (or size) variant, built from its own photos with its own model and badge. */
export type ProductVariant = {
  id: number; kind: string; name: string; colour_hex: string | null;
  stated_mm: [number, number, number] | null;
  badge: Badge | null; badge_info: { label: string; short: string } | null;
  model: ModelInfo | null; photos: ProductPhoto[]; qa: QaInfo | null;
  /** what the seller changed on this model in the refine chat */
  edits: string[];
};

export type Product = {
  id: number; title: string; category: string; price: number; sold: number; stock: number;
  description: string; finish: string; cover_url: string | null;
  stated_mm: [number, number, number] | null;
  badge: Badge | null;
  badge_info: { label: string; short: string } | null;
  /** the colour of the product's own photos and model, when it has colour variants */
  colour_name: string | null; colour_hex: string | null;
  /** where the photos come from, when they are not the seller's own */
  credit: string | null;
  photos: ProductPhoto[];
  model: ModelInfo | null;
  variants: ProductVariant[];
  qa: QaInfo | null;
  /** what the seller changed on the model in the refine chat; empty = as generated */
  edits: string[];
  size_check: SizeCheck | null;
  /** "scan" when the 3D model is the seller's LiDAR scan at its measured size */
  measured_by: "scan" | null;
  scan: ScanInfo | null;
};

/** The product as shown in one colour: the base listing (key "base") or one of its variants (key = id). */
export type Option = {
  key: string; name: string; hex: string | null;
  model: ModelInfo | null; photos: ProductPhoto[]; badge: Badge | null;
  badge_info: Product["badge_info"]; qa: QaInfo | null; stated_mm: Product["stated_mm"]; edits: string[];
};

export function optionsOf(p: Product): Option[] {
  const base: Option = {
    key: "base", name: p.colour_name || "Original", hex: p.colour_hex, model: p.model, photos: p.photos,
    badge: p.badge, badge_info: p.badge_info, qa: p.qa, stated_mm: p.stated_mm, edits: p.edits ?? [],
  };
  return [base, ...p.variants.filter(v => v.kind === "colour" && v.model).map(v => ({
    key: String(v.id), name: v.name, hex: v.colour_hex, model: v.model, photos: v.photos.length ? v.photos : p.photos,
    badge: v.badge, badge_info: v.badge_info, qa: v.qa, stated_mm: v.stated_mm ?? p.stated_mm, edits: v.edits ?? [],
  }))];
}

/** POST /api/products/{id}/fit. Every number in `answer` comes from the backend's fit maths. */
export type FitSpace = { width: number | null; depth: number | null; height: number | null };
export type FitResult = {
  fits: boolean | null;  // null: the width of the space was not found
  space_mm: FitSpace; product_mm: { length: number; width: number; height: number };
  clearance_mm: number; turned: boolean; turning_helps: boolean;
  spare_mm: { each_side: number; depth: number | null; height: number | null } | null;
  answer: string; source: "gpt" | "mock" | "rules" | "form";
};

/** POST /api/rooms/read-plan: the rooms and sizes written on the buyer's floor plan, in cm (w: the first size written,
 *  d: the second). In mock mode the rooms are a practice plan, not read from the picture. */
export type PlanRoom = { name: string; w: number; d: number; written: string };
export type PlanReading = {
  rooms: PlanRoom[]; unsized: string[]; not_a_plan: boolean; practice: boolean;
  source: "gpt" | "practice"; note: string | null; agent_mode: "live" | "mock";
};

export type SiteStatus = {
  ok: boolean; worker_online: boolean; agent_mode: string; public_url: string | null; products_live: number;
};

export type ApiError = Error & { status?: number };

export async function getJson<T>(url: string): Promise<T> {
  const demo = await demoAnswer("GET", url);  // demo mode only: the recorded run answers (lib/demo-api.ts)
  if (demo !== null) return demo as T;
  if (SHOWCASE) return await showcaseAnswer("GET", url) as T;
  const r = await fetch(url, { cache: "no-store" });
  if (!r.ok) {
    let msg = r.status === 404 ? "Not found" : `The server answered ${r.status}`;
    try { const j = await r.json(); if (typeof j.detail === "string") msg = j.detail; } catch {}
    throw Object.assign(new Error(msg), { status: r.status });
  }
  return r.json();
}

type State<T> = { url: string | null; data: T | null; error: ApiError | null };

/** Load JSON from the backend. `url = null` skips the request. */
export function useApi<T>(url: string | null) {
  const [state, setState] = useState<State<T>>({ url: null, data: null, error: null });
  const [tick, setTick] = useState(0);
  useEffect(() => {
    if (!url) return;
    let live = true;
    getJson<T>(url)
      .then(data => { if (live) setState({ url, data, error: null }); })
      .catch(error => { if (live) setState({ url, data: null, error }); });
    return () => { live = false; };
  }, [url, tick]);
  const reload = useCallback(() => { setState({ url: null, data: null, error: null }); setTick(t => t + 1); }, []);
  const current = state.url === url;
  return {
    data: current ? state.data : null,
    error: current ? state.error : null,
    loading: !!url && !current,
    reload,
  };
}

/** POST, PATCH or DELETE. Pass a plain object for JSON or a FormData for uploads. */
export async function send<T>(method: "POST" | "PATCH" | "DELETE", url: string, body?: object | FormData): Promise<T> {
  const demo = await demoAnswer(method, url, body);
  if (demo !== null) return demo as T;
  if (SHOWCASE) return await showcaseAnswer(method, url, body) as T;
  const form = typeof FormData !== "undefined" && body instanceof FormData;
  let r: Response;
  try {
    r = await fetch(url, {
      method,
      headers: body && !form ? { "Content-Type": "application/json" } : undefined,
      body: form ? (body as FormData) : body ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw new Error("The shop server did not answer. Check that it is running, then try again.");
  }
  if (!r.ok) {
    let msg = `The server answered ${r.status}`;
    try {
      const j = await r.json();
      if (typeof j.detail === "string") msg = j.detail;
      else if (Array.isArray(j.detail) && j.detail[0]?.msg) msg = fieldMessage(j.detail[0]);
    } catch {}
    throw Object.assign(new Error(msg), { status: r.status });
  }
  return r.json();
}

/** POST a 3D scan file (GLB, metres) from another scan app, with upload progress (fetch has none).
 *  onProgress gets 0 to 1 while the file is sent; the backend then measures and checks it. */
export function uploadScan(productId: number, file: File, onProgress: (share: number) => void): Promise<SellerProduct> {
  if (SHOWCASE) return Promise.reject(new Error(LOCAL_ONLY));
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", `/api/seller/products/${productId}/scan`);
    xhr.upload.onprogress = e => { if (e.lengthComputable) onProgress(e.loaded / e.total); };
    xhr.onerror = () => reject(new Error("The upload stopped. Check your connection, then try again."));
    xhr.onload = () => {
      let j: { detail?: unknown } | null = null;
      try { j = JSON.parse(xhr.responseText); } catch {}
      if (xhr.status >= 200 && xhr.status < 300 && j) { resolve(j as SellerProduct); return; }
      const msg = typeof j?.detail === "string" ? j.detail
        : xhr.status === 413 ? "This scan is too large. Export it with less detail, then upload it again."
        : `The server answered ${xhr.status}`;
      reject(Object.assign(new Error(msg), { status: xhr.status }));
    };
    const body = new FormData();
    body.append("file", file);
    body.append("app", "Uploaded file");
    xhr.send(body);
  });
}

const FIELD: Record<string, string> = {
  title: "Product name", price: "Price", stock: "Stock", description: "Description",
  length_mm: "Length", width_mm: "Width", height_mm: "Height",
};
function fieldMessage(d: { loc?: (string | number)[]; msg: string }) {
  const key = String(d.loc?.[d.loc.length - 1] ?? "");
  return `${FIELD[key] ?? key}: ${d.msg.replace(/^Input should be/, "must be")}`;
}

export type JobInfo = {
  id: number; state: string; attempt: number; auto_attempt: number; max_auto: number; progress: number; error: string | null;
  active: boolean; queue_position: number | null; stages: { key: string; label: string }[];
};

/** What the capture copilot said about one photo. tilt_deg: how far the camera pointed below level. */
export type PhotoCheck = {
  accept: boolean; issues: string[]; instruction: string | null; source: "gpt" | "mock" | "rules"; tilt_deg: number | null;
  /** where the product sat in the photo (x0, y0, x1, y1 as fractions), and the photo's width / height */
  box?: [number, number, number, number] | null; aspect?: number | null;
  /** advice that is not a reason to retake, for example a different distance from the front photo */
  tip?: string | null;
};

/** A colour as the seller sees it. "review": passed its quality check, waits for the seller to publish it.
 *  "ready": shown to buyers while the listing is live. simulated: a sample from the test generator, never published. */
export type SellerColour = {
  id: number; name: string; colour_hex: string | null; badge: Badge | null; simulated: boolean;
  status: "draft" | "generating" | "needs_action" | "review" | "ready"; glb_url: string | null; reason: string | null;
  photos: SellerPhoto[]; missing: string[]; can_generate: boolean; job: JobInfo | null;
  /** the colour read from the front photo; colour_differs: the seller's swatch is clearly not that colour */
  photo_hex: string | null; colour_differs: boolean;
};

export type SellerPhoto = { view: string; required: boolean; url: string | null; thumb_url: string | null; check: PhotoCheck | null };

export type SellerProduct = {
  id: number; title: string; category: string; price: number; stock: number; description: string; finish: string;
  length_mm: number | null; width_mm: number | null; height_mm: number | null;
  size_source: "typed" | "label" | "scan" | "none";
  status: "draft" | "generating" | "needs_action" | "review" | "live";
  badge: Badge | null; cover_url: string | null; rotate_steps: number;
  photos: SellerPhoto[];
  missing: string[]; can_generate: boolean;
  job: JobInfo | null; worker_online: boolean; agent_mode: "live" | "mock";
  model: ModelInfo | null;
  renders: Record<string, string>; iou: Record<string, number>; simulated: boolean; colours: SellerColour[];
  /** the colour of the product in its own photos */
  colour_name: string | null; colour_hex: string | null; photo_hex: string | null; colour_differs: boolean;
  qa: (NonNullable<Product["qa"]> & {
    reason: string; source: "gpt" | "mock" | "rules";
    action: { view?: string; instruction?: string; reason?: string; missing_parts?: string[]; scan_mm?: [number, number, number] } | null;
  }) | null;
  options: { categories: string[]; finishes: string[] };
  /** what the seller changed in the refine chat on the version shown, oldest first */
  edits: string[];
  size_check: SellerSizeCheck | null;
  /** the 3D scan behind the model; null when the model was made from photos */
  scan: SellerScan | null;
};

/** What the listing reader found (POST /api/seller/read-listing). Sizes in mm; nothing is saved. */
export type FoundSize = {
  length_mm: number | null; width_mm: number | null; height_mm: number | null; text: string; complete: boolean;
};
export type ListingReading = {
  description: FoundSize | null;
  label: FoundSize | null;
  size: { length_mm: number; width_mm: number; height_mm: number; source: "label" | "description" } | null;
  conflicts: { dimension: "length" | "width" | "height"; description_mm: number; label_mm: number }[];
  finish: string | null;
  questions: string[];
  source: "gpt" | "mock" | "rules";
  note: string | null;
  agent_mode: "live" | "mock";
};
