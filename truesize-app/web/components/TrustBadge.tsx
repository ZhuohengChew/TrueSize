"use client";
import type { Badge, Product } from "@/lib/api";
import { cm, pct, sizeLine, WDH } from "@/lib/format";
import { CheckIcon, InfoIcon, RulerIcon } from "./icons";
import Sheet from "./Sheet";

/** The badge itself comes from geometry.true_size.badge_for; this file only words and colours it.
 *  Green means checked. Resized and seller's numbers stay neutral or grey. */
const STYLE: Record<Badge, { label: string; long: string; cls: string; icon: string; Icon: typeof CheckIcon }> = {
  verified: {
    label: "Checked", long: "Size checked against the seller's photos and stated size",
    cls: "bg-ok-soft text-ink", icon: "text-ok-text", Icon: CheckIcon,
  },
  corrected: {
    label: "Resized to seller's size", long: "The 3D model was resized to the seller's stated size",
    cls: "bg-sunken text-ink", icon: "text-ink", Icon: RulerIcon,
  },
  stated: {
    label: "Seller's number", long: "The size comes from the seller and could not be checked",
    cls: "bg-sunken text-muted", icon: "text-muted", Icon: InfoIcon,
  },
};

export const badgeLabel = (badge: Badge) => STYLE[badge].label;
export const badgeLong = (badge: Badge) => STYLE[badge].long;

/** A small tag, for lists (seller pages, badge sheet). */
/** stamp: a verified tag lands once with the "Checked" stamp (globals.css) */
/** iconOnly: just the icon in a round chip, for dense lists; the label shows on hover and screen readers hear it. */
export function BadgeTag({ badge, small, stamp, iconOnly }: { badge: Badge; small?: boolean; stamp?: boolean; iconOnly?: boolean }) {
  const { label, cls, icon, Icon } = STYLE[badge];
  if (iconOnly) {
    return (
      <span title={label} className={`inline-grid h-6 w-6 place-items-center rounded-full ${cls}`}>
        <Icon size={13} strokeWidth={2.4} className={icon} aria-hidden="true" /><span className="sr-only">{label}</span>
      </span>
    );
  }
  return (
    <span className={`inline-flex items-center gap-1 rounded-lg font-semibold ${cls} ${small ? "px-1.5 py-0.5 text-[11.5px]" : "px-2.5 py-1 text-[13px]"} ${stamp && badge === "verified" ? "stamp" : ""}`}>
      <Icon size={small ? 13 : 15} strokeWidth={2.4} className={icon} />{label}
    </span>
  );
}

/** The status inside a line of text: a plain tick beside "Checked", plain words otherwise. */
export function BadgeStatus({ badge, stamp }: { badge: Badge; stamp?: boolean }) {
  if (badge === "verified") {
    return <span className={`inline-flex items-center gap-1 text-[13px] font-bold text-ok-text ${stamp ? "stamp" : ""}`}><CheckIcon size={15} strokeWidth={3} />Checked</span>;
  }
  return <span className={`text-[13px] ${badge === "corrected" ? "font-semibold text-ink" : "text-muted"}`}>{STYLE[badge].label}</span>;
}

function Row({ ok, title, text }: { ok: boolean | null; title: string; text: string }) {
  return (
    <li className="flex gap-3 py-3">
      <span className={`mt-0.5 grid h-7 w-7 shrink-0 place-items-center rounded-full ${ok === true ? "bg-ok-soft text-ok-text" : "bg-sunken text-muted"}`}>
        {ok === true ? <CheckIcon size={15} strokeWidth={2.6} /> : ok === false ? <RulerIcon size={15} /> : <InfoIcon size={15} />}
      </span>
      <div><p className="text-sm font-semibold">{title}</p><p className="mt-0.5 text-sm text-muted">{text}</p></div>
    </li>
  );
}

/** The seller's optional card or A4 photo (api/app/size_check.py): the width measured on the floor. */
function SizeRow({ check: c }: { check: NonNullable<Product["size_check"]> }) {
  const against = c.ref === "card" ? "a bank card" : "an A4 sheet";
  const blurred = c.ref === "card" ? " The card was blurred before the photo was saved." : "";
  const text = c.match === true
    ? `${cm(c.measured_mm)} against ${against} in the seller's photo. The seller typed ${cm(c.typed_mm!)}.${blurred}`
    : c.match === false
      ? `${cm(c.measured_mm)} against ${against} in the seller's photo, but the seller typed ${cm(c.typed_mm!)}. That is more than ${Math.round(c.tolerance * 100)}% apart, so this size is not marked "Checked".${blurred}`
      : `${cm(c.measured_mm)} against ${against} in the seller's photo.${blurred}`;
  return <Row ok={c.match} title={`Width measured with ${c.ref === "card" ? "a card" : "an A4 sheet"}`} text={text} />;
}

/** The model is the seller's LiDAR scan (api/app/scan.py): measured, not made by AI, never resized. */
function ScanRow({ scan: c }: { scan: NonNullable<Product["scan"]> }) {
  const [w, d, h] = c.scan_mm;
  const text = `The seller scanned the product with an iPhone's LiDAR sensor: ${cm(w)} wide, ${cm(d)} deep, ${cm(h)} high.` + (
    c.match === true ? ` That matches the stated size within ${Math.round(c.tolerance * 100)}%.`
      : c.match === false && c.typed_mm ? ` The seller stated ${sizeLine(c.typed_mm)}, more than ${Math.round(c.tolerance * 100)}% apart, so this size is not marked "Checked".`
        : "");
  return <Row ok={c.match} title="Measured by a 3D scan" text={text} />;
}

export function BadgeSheet({ product, open, onClose }: { product: Product; open: boolean; onClose: () => void }) {
  const { badge, qa, model, stated_mm } = product;
  if (!badge) return null;
  const scan = product.measured_by === "scan" ? product.scan : null;
  const limit = qa ? Math.round(qa.tolerance * 100) : 10;
  const ratiosKnown = qa?.wl_error != null && qa?.hl_error != null;
  const ratiosOk = ratiosKnown && Math.abs(qa!.wl_error!) <= qa!.tolerance && Math.abs(qa!.hl_error!) <= qa!.tolerance;
  const intro: Record<Badge, string> = {
    verified: "The 3D model's shape matched both the seller's photos and the stated size.",
    corrected: "The AI-made model's proportions were not close enough to the stated size, so it was resized to match it exactly.",
    stated: "The seller has not given a measured size, so the model's size could not be checked.",
  };
  return (
    <Sheet open={open} onClose={onClose} title="How this size was checked">
      <div className="mb-3"><BadgeTag badge={badge} /></div>
      <p className="text-sm">{scan ? product.badge_info?.short : intro[badge]}</p>
      <ul className="mt-2 divide-y divide-rule">
        {scan && <ScanRow scan={scan} />}
        {product.size_check && !scan && <SizeRow check={product.size_check} />}
        <Row
          ok={stated_mm ? true : null}
          title="Size given by the seller"
          // the seller may type the two floor sides in either order; the longer one is the width
          text={stated_mm
            ? `${cm(Math.max(stated_mm[0], stated_mm[1]))} wide, ${cm(Math.min(stated_mm[0], stated_mm[1]))} deep, ${cm(stated_mm[2])} high.`
            : "Not provided yet."}
        />
        {!scan && <Row
          ok={ratiosKnown ? ratiosOk : null}
          title="Proportions of the 3D model"
          text={ratiosKnown
            ? `Before resizing, depth-to-width was ${pct(qa!.wl_error!)} and height-to-width was ${pct(qa!.hl_error!)} off the stated size. The limit for "Checked" is ${limit}%.`
            : "Could not be compared without a stated size."}
        />}
        {!scan && <Row
          ok={qa?.mean_iou != null ? qa.mean_iou >= qa.min_iou : null}
          title="Match with the seller's photos"
          text={qa?.mean_iou != null
            ? `The model's outline overlaps the photos by ${Math.round(qa.mean_iou * 100)}% (needs ${Math.round(qa.min_iou * 100)}%).`
            : "Not scored for this listing."}
        />}
        {product.edits?.length > 0 && (
          <Row
            ok={null}
            title="Edited by the seller"
            text={`The seller changed the model to match the product: ${product.edits.join(", ").toLowerCase()}. Every change was checked against the seller's photos, and the size cannot be changed this way.`}
          />
        )}
        {model && (
          <Row
            ok={stated_mm ? true : null}
            title="Size of the model you see"
            text={`Measured from the 3D file: ${cm(model.length_mm)} ${WDH[0].toLowerCase()}, ${cm(model.width_mm)} ${WDH[1].toLowerCase()}, ${cm(model.height_mm)} ${WDH[2].toLowerCase()}. In your room it appears at this size. Placement can be off by a few percent, depending on your phone and the lighting.`}
          />
        )}
      </ul>
      <p className="mt-2 rounded-xl bg-page p-3 text-[13px] text-muted">
        These numbers are measured by code. The AI assistant explains them but cannot change them.
      </p>
    </Sheet>
  );
}
