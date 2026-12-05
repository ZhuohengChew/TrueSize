"use client";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { optionsOf, useApi, type ModelInfo, type Option, type Product } from "@/lib/api";
import { cm, WDH } from "@/lib/format";
import { ChevronIcon } from "./icons";

/** Side-by-side compare (docs/01 B8): two colours of one product, or two products, at the same scale.
 *  URL: /compare?a=<productId>:<colour>&b=<productId>:<colour>, where colour is "base" or a variant id. */

type Side = { pid: string; key: string };
type MV = HTMLElement & {
  getCameraOrbit(): { theta: number; phi: number; radius: number };
  cameraOrbit: string;
  jumpCameraToGoal(): void;
};

function parse(v: string | null): Side | null {
  const [pid, key] = (v ?? "").split(":");
  return /^\d+$/.test(pid) ? { pid, key: key || "base" } : null;
}

/** One camera for both: the same distance and lens, aimed at the same height, so equal size on screen
 *  means equal real size. Zoom is off so the two can never drift apart. */
function camera(a: ModelInfo, b: ModelInfo) {
  const m = (x: number) => x / 1000;
  const span = Math.max(...[a, b].map(x => Math.hypot(m(x.length_mm), m(x.width_mm), m(x.height_mm))));
  const h = Math.max(m(a.height_mm), m(b.height_mm));
  return { radius: span * 2.1, target: `0m ${(h / 2).toFixed(3)}m 0m` };
}

function Viewer({ model, alt, cam, onTurn }: {
  model: ModelInfo; alt: string; cam: { radius: number; target: string }; onTurn: (el: MV) => void;
}) {
  const el = useRef<MV | null>(null);
  const [ready, setReady] = useState(false);
  useEffect(() => {
    let live = true;
    import("@google/model-viewer").then(() => { if (live) setReady(true); });
    return () => { live = false; };
  }, []);
  useEffect(() => {
    const mv = el.current;
    if (!mv || !ready) return;
    // turning one model turns the other to the same angle
    const onChange = (e: Event) => {
      if ((e as CustomEvent).detail?.source === "user-interaction") onTurn(mv);
    };
    mv.addEventListener("camera-change", onChange);
    return () => mv.removeEventListener("camera-change", onChange);
  }, [ready, onTurn]);
  return (
    <model-viewer ref={el} data-compare="" src={model.glb_url} alt={alt} camera-controls="" disable-zoom="" disable-pan=""
      // "none": swipes on the model turn it and never scroll the page (same as the product page)
      touch-action="none" interaction-prompt="none" field-of-view="30deg"
      camera-orbit={`35deg 72deg ${cam.radius.toFixed(3)}m`} camera-target={cam.target}
      // the distance is pinned: model-viewer would otherwise cap it per model and break the shared scale
      min-camera-orbit={`auto 10deg ${cam.radius.toFixed(3)}m`} max-camera-orbit={`auto 95deg ${cam.radius.toFixed(3)}m`}
      shadow-intensity="1" environment-image="neutral" tone-mapping="neutral" exposure="0.8"
      style={{ width: "100%", height: "100%", background: "transparent" }} />
  );
}

function Picker({ product, value, onChange, label }: {
  product: Product; value: string; onChange: (key: string) => void; label: string;
}) {
  const options = optionsOf(product).filter(o => o.model);
  return (
    <label className="block min-w-0">
      <span className="text-[12.5px] font-semibold text-muted">{label}</span>
      <select value={value} onChange={e => onChange(e.target.value)}
        className="mt-1 h-11 w-full rounded-xl border border-line bg-surface px-2 text-sm">
        {options.map(o => <option key={o.key} value={o.key}>{o.name}</option>)}
      </select>
    </label>
  );
}

const pick = (p: Product, key: string): Option => {
  const all = optionsOf(p);
  return all.find(o => o.key === key && o.model) ?? all.find(o => o.model) ?? all[0];
};

export default function CompareView() {
  const q = useSearchParams();
  const router = useRouter();
  const a = parse(q.get("a")), b = parse(q.get("b")) ?? a;
  const pa = useApi<Product>(a ? `/api/products/${a.pid}` : null);
  const pb = useApi<Product>(b ? `/api/products/${b.pid}` : null);

  if (!a || !b) {
    return <Message title="Nothing to compare" text="Open a product with several colours and choose Compare colours." />;
  }
  if (pa.loading || pb.loading) {
    return <div className="mx-auto max-w-6xl p-4"><div className="skeleton h-[60vh] w-full rounded-xl" /></div>;
  }
  if (!pa.data || !pb.data) {
    return <Message title="The products could not be loaded" text="One of them may have been removed, or the shop server is not running." />;
  }
  const A = pick(pa.data, a.key), B = pick(pb.data, b.key);
  const same = pa.data.id === pb.data.id;
  const set = (side: "a" | "b", key: string) => {
    const next = new URLSearchParams(q.toString());
    next.set(side, `${side === "a" ? a.pid : b.pid}:${key}`);
    router.replace(`/compare?${next.toString()}`, { scroll: false });
  };
  // keep both cameras at the same angle
  const follow = (from: MV) => {
    const to = Array.from(document.querySelectorAll<MV>("model-viewer[data-compare]")).find(x => x !== from);
    if (!to) return;
    const o = from.getCameraOrbit();
    to.cameraOrbit = `${o.theta}rad ${o.phi}rad ${o.radius}m`;
    to.jumpCameraToGoal();
  };

  if (!A.model || !B.model) {
    return <Message title="No 3D model yet" text="These colours do not have a finished 3D model to compare." />;
  }
  const cam = camera(A.model, B.model);
  const rows = WDH.map((k, n) => {
    const key = (["length_mm", "width_mm", "height_mm"] as const)[n];
    return { k, a: A.model![key], b: B.model![key] };
  });
  const nameA = same ? A.name : `${pa.data.title} (${A.name})`;
  const nameB = same ? B.name : `${pb.data.title} (${B.name})`;

  return (
    <div className="mx-auto max-w-6xl px-0 pb-10 sm:px-4 sm:py-4">
      <nav className="flex items-center gap-1 px-4 py-3 text-xs text-muted sm:px-0" aria-label="Breadcrumb">
        <Link href={`/product/${pa.data.id}`} className="truncate hover:text-ink">{pa.data.title}</Link>
        <ChevronIcon size={12} /><span className="text-ink">Compare</span>
      </nav>
      <div className="bg-surface p-4 sm:rounded-2xl sm:ring-1 sm:ring-inset sm:ring-card-line">
        <h1 className="text-lg font-semibold">{same ? `Compare colours: ${pa.data.title}` : "Compare products"}</h1>
        <p className="mt-1 text-sm text-muted">Both are shown at the same scale. Turn either one; the other follows.</p>

        <div className="mt-4 grid grid-cols-2 gap-3">
          <Picker product={pa.data} value={A.key} onChange={k => set("a", k)} label="Left" />
          <Picker product={pb.data} value={B.key} onChange={k => set("b", k)} label="Right" />
        </div>

        <div className="mt-3 grid grid-cols-2 gap-2 sm:gap-4">
          {[{ o: A, n: nameA }, { o: B, n: nameB }].map(({ o, n }, i) => (
            <figure key={i} className="min-w-0">
              <div className="aspect-[3/4] w-full overflow-hidden rounded-[14px] bg-surface ring-1 ring-inset ring-card-line sm:aspect-square">
                <Viewer key={o.model!.glb_url} model={o.model!} alt={`3D model, ${n}`} cam={cam} onTurn={follow} />
              </div>
              <figcaption className="mt-1.5 flex items-center gap-2 text-sm font-semibold">
                <span className="h-4 w-4 shrink-0 rounded-full border border-black/15" style={{ background: o.hex ?? "#ddd" }} />
                <span className="truncate">{n}</span>
              </figcaption>
            </figure>
          ))}
        </div>

        <table className="mt-5 w-full text-sm">
          <caption className="mb-2 text-left text-[17px] font-bold">Measured size of each 3D model</caption>
          <thead>
            <tr className="border-b border-line text-left text-[13px] text-muted">
              <th className="py-2 font-semibold" scope="col"></th>
              <th className="py-2 font-semibold" scope="col">{A.name}</th>
              <th className="py-2 font-semibold" scope="col">{B.name}</th>
              <th className="py-2 font-semibold" scope="col">Difference</th>
            </tr>
          </thead>
          <tbody>
            {rows.map(r => {
              const d = r.b - r.a;
              return (
                <tr key={r.k} className="num border-b border-rule">
                  <th scope="row" className="py-2 text-left font-semibold">{r.k}</th>
                  <td className="py-2">{cm(r.a)}</td>
                  <td className="py-2">{cm(r.b)}</td>
                  <td className="py-2 text-muted">{Math.abs(d) < 5 ? "Same" : `${d > 0 ? "+" : "−"}${cm(Math.abs(d))}`}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
        {same && <p className="mt-2 text-xs text-muted">Each colour is a separate 3D model made from its own photos, so small differences come from the generator, not the product.</p>}
      </div>
    </div>
  );
}

function Message({ title, text }: { title: string; text: string }) {
  return (
    <div className="mx-auto max-w-md px-4 py-20 text-center">
      <h1 className="text-[22px] font-extrabold tracking-tight">{title}</h1>
      <p className="mt-2 text-sm text-muted">{text}</p>
      <Link href="/" className="mt-5 inline-grid h-11 place-items-center rounded-xl border border-line bg-surface px-5 text-sm font-semibold">Back to shop</Link>
    </div>
  );
}
