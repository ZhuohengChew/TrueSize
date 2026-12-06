"use client";
import QRCode from "qrcode";
import { useEffect, useState } from "react";
import { useApi, type SiteStatus } from "@/lib/api";
import { isAndroid, isMobileDevice } from "@/lib/nativeAr";
import { ArIcon, CheckIcon, PhoneIcon, RulerIcon } from "./icons";
import Sheet from "./Sheet";

/** Google's list of Android phones with AR (ARCore). Every iPhone from the 6s on has AR, so iPhones need no list. */
const AR_PHONES = "https://developers.google.com/ar/devices";

function SupportedPhones() {
  return (
    <p className="mt-3 text-center">
      <a href={AR_PHONES} target="_blank" rel="noopener noreferrer" className="text-[13px] font-semibold text-price underline">Supported phones</a>
    </p>
  );
}

const isLocal = (host: string) => host === "localhost" || host === "127.0.0.1" || host === "[::1]";

/** Phone: three short tips, then the camera opens. */
function PhoneSteps({ surface, sizeText, starting, onStart }: {
  surface: string; sizeText: string; starting: boolean; onStart: () => void;
}) {
  const steps = [
    { n: 1, title: `Point your camera at the ${surface}`, text: "Pick a clear, well-lit spot." },
    { n: 2, title: "Move your phone slowly side to side", text: "This lets the phone measure the surface, so the size is right." },
    { n: 3, title: "The product appears at real size", text: `It is locked to ${sizeText}. Drag to move it, twist with two fingers to turn it.` },
  ];
  return (
    <>
      <div className="mb-4 grid h-28 place-items-center rounded-2xl bg-page text-ink">
        <span className="sway"><PhoneIcon size={56} /></span>
      </div>
      <ol className="space-y-3">
        {steps.map(s => (
          <li key={s.n} className="flex gap-3">
            <span className="grid h-6 w-6 shrink-0 place-items-center rounded-full bg-ink text-xs font-bold text-white">{s.n}</span>
            <div><p className="text-sm font-semibold">{s.title}</p><p className="text-sm text-muted">{s.text}</p></div>
          </li>
        ))}
      </ol>
      <button
        onClick={onStart} disabled={starting}
        className="mt-5 flex h-12 w-full items-center justify-center gap-2 rounded-xl bg-brand text-base font-bold text-white hover:bg-brand-dark disabled:opacity-70"
      >
        <ArIcon size={20} />{starting ? "Opening camera…" : "Open camera"}
      </button>
      {isAndroid() && <SupportedPhones />}
    </>
  );
}

/** The link a phone can open: this page with ?ar=1, on the public address when the laptop uses localhost. */
function useQrLink() {
  const here = typeof window === "undefined" ? null : window.location;
  const local = here ? isLocal(here.hostname) : false;
  const { data: status, loading } = useApi<SiteStatus>(local ? "/api/status" : null);
  const origin = !here ? null : local ? status?.public_url ?? null : here.origin;
  const link = origin && here ? `${origin}${here.pathname}?ar=1` : null;
  const [qr, setQr] = useState<{ link: string; svg: string } | null>(null);
  useEffect(() => {
    if (!link) return;
    let live = true;
    QRCode.toString(link, { type: "svg", margin: 1, errorCorrectionLevel: "M", color: { dark: "#1f2433", light: "#ffffff" } })
      .then(svg => { if (live) setQr({ link, svg }); });
    return () => { live = false; };
  }, [link]);
  return { link, loading, svg: qr?.link === link ? qr.svg : null };
}

function CopyLink({ link, label = "Copy link instead" }: { link: string; label?: string }) {
  const [copied, setCopied] = useState(false);
  return (
    <button
      onClick={async () => {
        try { await navigator.clipboard.writeText(link); setCopied(true); setTimeout(() => setCopied(false), 2000); } catch {}
      }}
      className="h-11 text-left text-sm font-bold text-price"
    >
      {copied ? "Link copied" : label}
    </button>
  );
}


const Chips = () => (
  <div className="flex flex-wrap gap-2">
    <span className="flex h-8 items-center gap-1.5 rounded-lg bg-page px-2.5 text-[13.5px] font-semibold"><RulerIcon size={16} />Real size</span>
    <span className="flex h-8 items-center gap-1.5 rounded-lg bg-page px-2.5 text-[13.5px] font-semibold"><CheckIcon size={16} strokeWidth={2.4} />No app needed</span>
  </div>
);

/** Laptop: no AR here, so the product page shows this card to hand the same product over to a phone.
 *  The QR code needs an address a phone can open. On localhost that is the public one from tools/tunnel.py
 *  (start.bat starts it); without it the card just asks the buyer to open the page on their phone. */
export function QrCard() {
  const { link, loading, svg } = useQrLink();
  if (!link) {
    if (loading) return <div className="skeleton h-[152px] rounded-[14px]" />;
    return (
      <section aria-labelledby="qr-title" className="flex items-center gap-[18px] rounded-[14px] bg-surface p-4 ring-1 ring-inset ring-card-line">
        <div className="grid h-[120px] w-[120px] shrink-0 place-items-center rounded-[10px] bg-page text-ink"><PhoneIcon size={44} /></div>
        <div className="flex min-w-0 flex-col gap-2">
          <h2 id="qr-title" className="text-lg font-extrabold">See it in your room</h2>
          <p className="text-[13.5px] text-muted">Open this page on your phone</p>
          <Chips />
        </div>
      </section>
    );
  }
  return (
    <section aria-labelledby="qr-title" className="flex items-center gap-[18px] rounded-[14px] bg-surface p-4 ring-1 ring-inset ring-card-line">
      <div className="w-[120px] shrink-0 rounded-[10px] bg-surface p-1.5 ring-1 ring-inset ring-card-line">
        {svg
          ? <div role="img" aria-label="QR code: opens this product in your room on your phone" dangerouslySetInnerHTML={{ __html: svg }} />
          : <div className="skeleton aspect-square w-full rounded" />}
      </div>
      <div className="flex min-w-0 flex-col gap-2">
        <h2 id="qr-title" className="text-lg font-extrabold">See it in your room</h2>
        <p className="text-[13.5px] text-muted">Scan with your phone camera</p>
        <Chips />
        <CopyLink link={link} />
      </div>
    </section>
  );
}

/** The same hand-over inside the sheet, for a laptop that opened "View in your room". */
function LaptopQr() {
  const { link, loading, svg } = useQrLink();
  if (!link) {
    if (loading) return <div className="skeleton mx-auto h-56 w-56 rounded-xl" />;
    return (
      <>
        <div className="mb-4 grid h-28 place-items-center rounded-2xl bg-page text-ink"><PhoneIcon size={52} /></div>
        <p className="text-center text-sm text-muted">Open this page on your phone to see it in your room.</p>
        <div className="mt-3 flex justify-center"><Chips /></div>
      </>
    );
  }
  return (
    <>
      <p className="text-sm text-muted">Scan with your phone camera to open this product there.</p>
      <div className="mx-auto mt-4 w-56 rounded-[14px] bg-surface p-3 ring-1 ring-inset ring-card-line">
        {svg
          ? <div role="img" aria-label="QR code for this product" dangerouslySetInnerHTML={{ __html: svg }} />
          : <div className="skeleton aspect-square w-full rounded" />}
      </div>
      <div className="mt-4 flex justify-center"><Chips /></div>
      <div className="mt-2 flex justify-center"><CopyLink link={link} /></div>
    </>
  );
}

/** A phone that cannot start AR (yet): the 3D model is still loading, or this browser has no AR. */
function PhoneWaiting({ loading }: { loading: boolean }) {
  const { link } = useQrLink();
  return (
    <>
      <div className="mb-4 grid h-28 place-items-center rounded-2xl bg-page text-ink"><PhoneIcon size={52} /></div>
      <p role="status" className="text-center text-sm font-semibold">{loading ? "Loading 3D…" : "AR does not open in this browser"}</p>
      {!loading && link && <div className="mt-2 flex justify-center"><CopyLink link={link} label="Copy link for Safari" /></div>}
      {!loading && isAndroid() && <SupportedPhones />}
    </>
  );
}

export default function ArSheet({ open, onClose, canAR, surface, sizeText, starting, onStart, onNative }: {
  open: boolean; onClose: () => void; canAR: boolean | null; // null: the 3D model is still loading
  surface: string; sizeText: string; starting: boolean; onStart: () => void; onNative?: () => void;
}) {
  return (
    <Sheet open={open} onClose={onClose} title={canAR || isMobileDevice() ? "View in your room" : "See it in your room"}>
      {canAR
        ? <PhoneSteps surface={surface} sizeText={sizeText} starting={starting} onStart={onStart} />
        : isMobileDevice() ? <PhoneWaiting loading={canAR === null} /> : <LaptopQr />}
      {onNative && <button onClick={onNative} className="mt-3 w-full rounded-xl border border-line p-3 text-sm font-semibold">Open the TrueSize Android app</button>}
    </Sheet>
  );
}
