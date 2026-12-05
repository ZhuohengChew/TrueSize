"use client";
import QRCode from "qrcode";
import { useEffect, useRef, useState } from "react";
import { uploadScan, type SellerProduct } from "@/lib/api";
import { scanLink, usePublicOrigin, type Device } from "@/lib/scanApp";
import { PhoneIcon, RulerIcon, UploadIcon } from "../icons";
import Sheet from "../Sheet";

const Chips = () => (
  <div className="flex flex-wrap justify-center gap-2">
    <span className="flex h-8 items-center gap-1.5 rounded-lg bg-page px-2.5 text-[13.5px] font-semibold"><PhoneIcon size={16} />LiDAR</span>
    <span className="flex h-8 items-center gap-1.5 rounded-lg bg-page px-2.5 text-[13.5px] font-semibold"><RulerIcon size={16} />Real size</span>
  </div>
);

/** A GLB from another scan app goes to the same endpoint as the TrueSize Scan app. */
function UploadScan({ productId, onUploaded }: { productId: number; onUploaded: (p: SellerProduct) => void }) {
  const file = useRef<HTMLInputElement>(null);
  const [sent, setSent] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const upload = async (f: File | undefined) => {
    if (!f) return;
    if (!/\.glb$/i.test(f.name)) { setError("Choose the scan's GLB file (its name ends in .glb)."); return; }
    setError(null); setSent(0);
    try { onUploaded(await uploadScan(productId, f, setSent)); }
    catch (e) { setError((e as Error).message); }
    setSent(null);
    if (file.current) file.current.value = "";
  };
  return (
    <div className="mt-5 border-t border-rule pt-4">
      <p className="text-sm font-bold">Or upload a scan file</p>
      <p className="mt-0.5 text-[13px] text-muted">From another scan app. Export it as GLB.</p>
      {sent === null ? (
        <button type="button" onClick={() => file.current?.click()}
          className="mt-3 flex h-11 items-center gap-1.5 rounded-xl border border-line px-4 text-sm font-semibold hover:border-ink">
          <UploadIcon size={17} />Upload scan
        </button>
      ) : (
        <div className="mt-3">
          <div className="h-2 overflow-hidden rounded-full bg-sunken" role="progressbar" aria-label="Upload"
            aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.round(sent * 100)}>
            <div className="h-full rounded-full bg-brand transition-[width]" style={{ width: `${Math.round(sent * 100)}%` }} />
          </div>
          <p className="mt-1.5 text-[13px] text-muted">{sent < 1 ? `Uploading… ${Math.round(sent * 100)}%` : "Measuring the scan…"}</p>
        </div>
      )}
      {error && <p role="alert" className="mt-2 text-xs text-bad">{error}</p>}
      <input ref={file} type="file" accept=".glb,model/gltf-binary" hidden onChange={e => upload(e.target.files?.[0])} aria-label="3D scan file" />
    </div>
  );
}

/** The 3D scan tile's sheet. iPhone: open TrueSize Scan on this listing. Laptop: a QR code of the same app link, for
 *  the iPhone's camera. Both: upload a GLB from another scan app instead. */
export default function ScanSheet({ productId, open, onClose, device, onUploaded }: {
  productId: number; open: boolean; onClose: () => void; device: Device | null; onUploaded: (p: SellerProduct) => void;
}) {
  const { origin, loading } = usePublicOrigin();
  const link = origin ? scanLink(productId, origin) : null;
  const [qr, setQr] = useState<{ link: string; svg: string } | null>(null);
  useEffect(() => {
    if (!link || !open) return;
    let live = true;
    QRCode.toString(link, { type: "svg", margin: 1, errorCorrectionLevel: "M", color: { dark: "#1f2433", light: "#ffffff" } })
      .then(svg => { if (live) setQr({ link, svg }); });
    return () => { live = false; };
  }, [link, open]);
  const svg = qr?.link === link ? qr.svg : null;

  return (
    <Sheet open={open} onClose={onClose} title="3D scan">
      <p className="mb-4 text-center text-sm">Works on iPhone 12 Pro and newer Pro models.</p>
      {device === "iphone" ? (
        <>
          <a href={scanLink(productId, window.location.origin)}
            className="grid h-12 place-items-center rounded-xl bg-brand text-sm font-bold text-white hover:bg-brand-dark">
            Open TrueSize Scan
          </a>
        </>
      ) : link ? (
        <>
          <p className="text-center text-sm text-muted">Scan with your iPhone camera</p>
          <div className="mx-auto mt-4 w-56 rounded-[14px] bg-surface p-3 ring-1 ring-inset ring-card-line">
            {svg
              ? <div role="img" aria-label="QR code: opens TrueSize Scan on this listing" dangerouslySetInnerHTML={{ __html: svg }} />
              : <div className="skeleton aspect-square w-full rounded" />}
          </div>
        </>
      ) : loading ? (
        <div className="skeleton mx-auto h-56 w-56 rounded-xl" />
      ) : (
        <>
          <div className="mb-4 grid h-28 place-items-center rounded-2xl bg-page text-ink"><PhoneIcon size={52} /></div>
          <p className="text-center text-sm text-muted">Open this page on your iPhone</p>
        </>
      )}
      <div className="mt-4"><Chips /></div>
      <UploadScan productId={productId} onUploaded={onUploaded} />
    </Sheet>
  );
}
