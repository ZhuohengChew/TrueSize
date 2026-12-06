"use client";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { SHOWCASE } from "@/lib/showcase-mode";
import { APK_PATH } from "@/lib/nativeAr";
import { ArIcon, CheckIcon, PhoneIcon } from "./icons";

/** Chrome lands here when "View in your room" is tapped on Android and the AR app is not installed. */
export default function ArAppView() {
  const back = useSearchParams().get("back");
  // only our own product pages, never an outside address
  const product = back && /^\/product\/[\w-]+\/?$/.test(back) ? back : null;

  return (
    <div className="mx-auto max-w-md px-4 py-8">
      <div className="rounded-2xl bg-surface p-5 ring-1 ring-inset ring-card-line">
        <div className="mb-4 grid h-24 place-items-center rounded-xl bg-brand-soft text-brand-dark">
          <PhoneIcon size={48} />
        </div>
        <h1 className="text-[22px] font-extrabold tracking-tight">Get the TrueSize AR app</h1>
        <p className="mt-1 text-sm text-muted">
          On Android, the app keeps the product fixed to your floor at 100% size. In-browser AR can drift and sway.
        </p>
        <ul className="mt-4 space-y-2 text-sm">
          {["Stays in one place while you walk around it", "Size is locked, it cannot be pinched bigger or smaller", "Free, about 40 MB, Android 8 or newer"].map(t => (
            <li key={t} className="flex gap-2"><CheckIcon size={18} strokeWidth={2.4} className="shrink-0 text-ink" />{t}</li>
          ))}
        </ul>
        {SHOWCASE ? <p className="mt-5 text-sm text-muted">Build the Android app from your local TrueSize checkout, or use in-browser AR on a supported phone.</p> : <>
        <a href={APK_PATH} download
          className="mt-5 flex h-12 w-full items-center justify-center gap-2 rounded-xl bg-brand text-base font-bold text-white hover:bg-brand-dark">
          <ArIcon size={20} />Download the app
        </a>
        <p className="mt-2 text-xs text-muted">
          The app is not on Google Play yet. After the download, open the file and allow the install when Android asks.
          Then go back and tap “View in your room” again.
        </p>
        </>}
        {product && (
          <div className="mt-5 border-t border-line pt-4 text-center">
            <Link href={`${product}?ar=web`} className="text-sm font-bold text-price">Use in-browser AR instead</Link>
            <span className="mx-2 text-line">·</span>
            <Link href={product} className="text-sm text-muted">Back to product</Link>
          </div>
        )}
      </div>
    </div>
  );
}
