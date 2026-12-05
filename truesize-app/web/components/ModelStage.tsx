"use client";
import { useEffect, useRef, useState } from "react";
import { cm, WDH } from "@/lib/format";
import { RulerIcon } from "./icons";

/** The parts of <model-viewer> this app uses. */
export type ViewerElement = HTMLElement & {
  canActivateAR: boolean;
  activateAR(): Promise<void>;
  getDimensions(): { x: number; y: number; z: number };
  getBoundingBoxCenter(): { x: number; y: number; z: number };
  /** true once the current src has loaded */
  loaded: boolean;
  src?: string | null;
  getCameraOrbit(): { theta: number; phi: number; radius: number };
  cameraOrbit: string;
  jumpCameraToGoal(): void;
  queryHotspot(name: string): { canvasPosition: { x: number; y: number } } | null;
  updateHotspot(h: { name: string; position?: string }): void;
  positionAndNormalFromPoint(x: number, y: number): {
    position: { x: number; y: number; z: number }; normal: { x: number; y: number; z: number };
  } | null;
};

/** A spot the seller tapped on the model, in the model's own frame (metres, y up, floor at 0). */
export type Pick = { position: [number, number, number]; normal: [number, number, number] };

type Box = { c: [number, number, number]; h: [number, number, number] };
type Pt = [number, number, number];

const pos = (p: Pt) => p.map(v => `${v.toFixed(5)}m`).join(" ");

/** Three measured edges that meet at the front-right bottom corner of the bounding box.
 *  names: what to call the longer floor side, the shorter one and the height. */
function edges(b: Box, names: readonly [string, string, string]) {
  const [cx, cy, cz] = b.c, [hx, hy, hz] = b.h;
  const o: Pt = [cx + hx, cy - hy, cz + hz];
  const x: Pt = [cx - hx, cy - hy, cz + hz];
  const y: Pt = [cx + hx, cy + hy, cz + hz];
  const z: Pt = [cx + hx, cy - hy, cz - hz];
  const mid = (a: Pt, b2: Pt): Pt => [(a[0] + b2[0]) / 2, (a[1] + b2[1]) / 2, (a[2] + b2[2]) / 2];
  const lengthOnZ = hz >= hx;
  return {
    dots: { o, x, y, z },
    /** the longer side on the floor (buyers call it the width, the seller form the length): the ruler's tape */
    widthAxis: lengthOnZ ? "z" : "x",
    labels: [
      { key: "lx", at: mid(o, x), name: lengthOnZ ? names[1] : names[0], mm: hx * 2000 },
      { key: "ly", at: mid(o, y), name: names[2], mm: hy * 2000 },
      { key: "lz", at: mid(o, z), name: lengthOnZ ? names[0] : names[1], mm: hz * 2000 },
    ],
  };
}

export default function ModelStage({ src, iosSrc, alt, measured = true, checked = false, rulerOn = false, names = WDH, onReady, onFail, onArStatus, onPick, marker, markerMm, still }: {
  /** true: the model does not turn by itself (before-and-after, where two models turn together) */
  still?: boolean;
  src: string; iosSrc?: string | null; alt: string;
  /** the size was checked (badge "verified"): the ruler shows a tick beside the width */
  checked?: boolean;
  /** start with the ruler on (the seller review, where the size is what is being checked) */
  rulerOn?: boolean;
  /** size-line names: buyers see width, depth, height (lib/format WDH); the seller form says length, width, height */
  names?: readonly [string, string, string];
  /** false when the real size is unknown: no size lines, no AR */
  measured?: boolean;
  onReady?: (el: ViewerElement) => void;
  /** the model file could not be loaded */
  onFail?: () => void;
  onArStatus?: (status: string) => void;
  /** set: a tap (not a drag) on the model reports the spot, and the model stops turning by itself */
  onPick?: (p: Pick) => void;
  /** the marked spot, shown as a ring about `markerMm` across */
  marker?: Pick | null;
  markerMm?: number;
}) {
  const el = useRef<ViewerElement | null>(null);
  const svg = useRef<SVGSVGElement>(null);
  const [defined, setDefined] = useState(false);
  const [loaded, setLoaded] = useState<{ src: string; box: Box } | null>(null);
  const [failed, setFailed] = useState<string | null>(null);
  // the ruler is off at first: the product comes first, the measuring when the buyer asks for it
  const [dimsOn, setDimsOn] = useState(rulerOn);
  const showDims = dimsOn && measured;
  const cb = useRef({ onReady, onFail, onArStatus, onPick });
  useEffect(() => { cb.current = { onReady, onFail, onArStatus, onPick }; });
  const picking = !!onPick;

  // a tap marks a spot; a drag still turns the model
  useEffect(() => {
    const mv = el.current;
    if (!mv || !defined || !picking) return;
    let down: { x: number; y: number } | null = null;
    const onDown = (e: PointerEvent) => { down = { x: e.clientX, y: e.clientY }; };
    const onUp = (e: PointerEvent) => {
      if (!down || Math.hypot(e.clientX - down.x, e.clientY - down.y) > 6) { down = null; return; }
      down = null;
      const r = mv.getBoundingClientRect();
      const hit = mv.positionAndNormalFromPoint(e.clientX - r.left, e.clientY - r.top);
      if (!hit) return;
      const { position: p, normal: n } = hit;
      cb.current.onPick?.({ position: [p.x, p.y, p.z], normal: [n.x, n.y, n.z] });
    };
    mv.addEventListener("pointerdown", onDown);
    mv.addEventListener("pointerup", onUp);
    return () => { mv.removeEventListener("pointerdown", onDown); mv.removeEventListener("pointerup", onUp); };
  }, [defined, picking]);

  const box = loaded?.src === src ? loaded.box : null;

  useEffect(() => {
    let live = true;
    import("@google/model-viewer").then(() => { if (live) setDefined(true); });
    return () => { live = false; };
  }, []);

  // model events
  useEffect(() => {
    const mv = el.current;
    if (!mv || !defined) return;
    const onLoad = () => {
      const d = mv.getDimensions(), c = mv.getBoundingBoxCenter();
      setLoaded({ src, box: { c: [c.x, c.y, c.z], h: [d.x / 2, d.y / 2, d.z / 2] } });
      setFailed(null);
      cb.current.onReady?.(mv);
    };
    const onError = () => { setFailed(src); cb.current.onFail?.(); };
    const onAr = (e: Event) => cb.current.onArStatus?.((e as CustomEvent).detail?.status ?? "");
    mv.addEventListener("load", onLoad);
    mv.addEventListener("error", onError);
    mv.addEventListener("ar-status", onAr);
    // a cached model can finish loading before this listener is attached; the spinner then waited forever
    // (React sets src as a property on the element, so the attribute can be empty)
    if (mv.loaded && (mv.src ?? mv.getAttribute("src")) === src) onLoad();
    return () => {
      mv.removeEventListener("load", onLoad);
      mv.removeEventListener("error", onError);
      mv.removeEventListener("ar-status", onAr);
    };
  }, [defined, src]);

  // dimension lines follow the camera
  useEffect(() => {
    const mv = el.current, s = svg.current;
    if (!mv || !s || !box || !showDims) return;
    // The turntable spin moves the model without a camera event, so redraw on every frame.
    let raf = 0;
    const draw = () => {
      raf = requestAnimationFrame(draw);
      const o = mv.queryHotspot("hotspot-dot-o")?.canvasPosition;
      s.querySelectorAll("line").forEach(line => {
        const end = mv.queryHotspot(`hotspot-dot-${line.dataset.to}`)?.canvasPosition;
        if (!o || !end) { line.setAttribute("visibility", "hidden"); return; }
        line.setAttribute("visibility", "visible");
        line.setAttribute("x1", o.x.toFixed(1)); line.setAttribute("y1", o.y.toFixed(1));
        line.setAttribute("x2", end.x.toFixed(1)); line.setAttribute("y2", end.y.toFixed(1));
        // one tick every 10 cm of the real edge, whatever the zoom
        const mm = Number(line.dataset.mm);
        if (mm > 0) {
          const per10 = Math.hypot(end.x - o.x, end.y - o.y) / (mm / 100);
          line.style.strokeDasharray = `1.2 ${Math.max(1.5, per10 - 1.2).toFixed(2)}`;
        }
      });
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, [box, showDims]);

  const e = box ? edges(box, names) : null;
  return (
    <div className="relative h-full w-full overflow-hidden">
      <model-viewer
        ref={el}
        src={src}
        ios-src={iosSrc || undefined}
        alt={alt}
        camera-controls=""
        // "none": every swipe on the model turns it. With "pan-y" an up or down swipe that did not start
        // sideways scrolled the page instead, which felt unstable on phones
        touch-action="none"
        // while the seller marks a spot the model holds still, so the tap lands where they aimed
        {...(picking || still ? {} : { "auto-rotate": "" })}
        auto-rotate-delay="1200"
        rotation-per-second="18deg"
        interaction-prompt="none"
        camera-orbit="35deg 68deg auto"
        min-camera-orbit="auto 10deg auto"
        max-camera-orbit="auto 95deg auto"
        shadow-intensity="1"
        shadow-softness="0.9"
        environment-image="neutral"
        tone-mapping="neutral"
        // 0.8: textures are matched to the seller's photos when the model is built, and this light makes a matte
        // texture look lighter than it is. Measured against the photos: at 1 the recliner came out 23 levels
        // lighter and the ottoman 12; at 0.8, +5 and -3. On a phone  1.5 was 15 to 35% too light.
        exposure="0.8"
        {...(measured ? { ar: "", "ar-modes": "webxr scene-viewer quick-look", "ar-scale": "fixed", "ar-placement": "floor" } : {})}
      >
        {/* our own button starts AR, so the built-in one is hidden */}
        <span slot="ar-button" hidden />
        {marker && (
          <span slot="hotspot-mark" className="pick-mark" data-position={pos(marker.position)}
            data-normal={marker.normal.map(v => `${v.toFixed(4)}m`).join(" ")}
            style={{ ["--mark" as string]: `${Math.max(18, Math.min(120, (markerMm ?? 10) * 2.2))}px` }}>
            <span className="sr-only">Marked spot</span>
          </span>
        )}
        {e && showDims && (
          <>
            {Object.entries(e.dots).map(([k, p]) => (
              <span key={k} slot={`hotspot-dot-${k}`} className="dim-dot" data-position={pos(p)} data-normal="0m 1m 0m" />
            ))}
            {e.labels.map(l => (
              <span key={l.key} slot={`hotspot-${l.key}`} className={`dim-label ${l.key === `l${e.widthAxis}` ? "dim-tape" : ""}`} data-position={pos(l.at)} data-normal="0m 1m 0m">
                <small>{l.name}</small>{cm(l.mm)}
                {checked && l.key === `l${e.widthAxis}` && <span className="dim-ok" aria-label="checked"> ✓</span>}
              </span>
            ))}
            <svg ref={svg} className="dim-lines pointer-events-none absolute inset-0 h-full w-full" aria-hidden="true">
              {(["x", "y", "z"] as const).map(a => a === e.widthAxis
                ? [<line key="tape" className="tape" data-to={a} visibility="hidden" />,
                  <line key="ticks" className="ticks" data-to={a} data-mm={e.labels.find(l => l.key === `l${a}`)?.mm} visibility="hidden" />]
                : <line key={a} data-to={a} visibility="hidden" />)}
            </svg>
          </>
        )}
      </model-viewer>

      {!box && !failed && (
        <div className="pointer-events-none absolute inset-0 grid place-items-center">
          <div className="flex items-center gap-3 rounded-xl bg-surface px-4 py-3 text-sm font-semibold shadow-float">
            <span className="h-5 w-5 animate-spin rounded-full border-[2.5px] border-line border-t-brand" />
            Loading 3D
          </div>
        </div>
      )}
      {failed === src && (
        <div className="absolute inset-0 grid place-items-center bg-surface p-6 text-center">
          <div>
            <p className="font-semibold">The 3D model could not be loaded</p>
            <p className="mt-1 text-sm text-muted">Check your connection and reload the page. The photos are still available.</p>
          </div>
        </div>
      )}
      {box && (
        <>
          {measured && <button
            onClick={() => setDimsOn(v => !v)} aria-pressed={showDims} aria-label="Ruler" title="Ruler"
            className={`absolute right-3 top-3 grid h-11 w-11 place-items-center rounded-xl border text-ink md:right-4 md:top-4 ${showDims ? "border-tape bg-tape/25" : "border-line bg-surface"}`}
          >
            <RulerIcon size={22} />
          </button>}
          <p className="frost pointer-events-none absolute left-3 top-3 grid h-8 place-items-center whitespace-nowrap rounded-lg px-2.5 text-xs font-semibold text-muted md:left-4 md:top-4">
            <span className="sm:hidden">Drag to turn</span><span className="hidden sm:inline">Drag to turn · pinch or scroll to zoom</span>
          </p>
        </>
      )}
    </div>
  );
}
