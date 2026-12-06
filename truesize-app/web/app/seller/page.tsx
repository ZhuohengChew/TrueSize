"use client";
import Link from "next/link";
import { useApi, type Badge } from "@/lib/api";
import { rm, sizeLine } from "@/lib/format";
import { CubeIcon } from "@/components/icons";
import { BadgeTag } from "@/components/TrustBadge";
import { SHOWCASE } from "@/lib/showcase-mode";
import { DEMO_PRODUCT_ID, useDemoMode } from "@/lib/demo";

type Row = {
  id: number; title: string; category: string; price: number; stock: number; status: string;
  badge: Badge | null; cover_url: string | null; has_3d: boolean; size_mm: [number, number, number] | null;
};

const STATUS: Record<string, { label: string; cls: string }> = {
  draft: { label: "Draft", cls: "bg-page text-muted" },
  generating: { label: "Generating 3D", cls: "bg-info-soft text-info" },
  needs_action: { label: "Needs action", cls: "bg-brand-soft text-brand-dark" },
  review: { label: "Ready to review", cls: "bg-info-soft text-info" },
  live: { label: "Live", cls: "bg-ok-soft text-ink" },
};

const NEXT: Record<string, { label: string; href: (id: number) => string }> = {
  draft: { label: "Continue", href: id => `/seller/${id}/photos` },
  generating: { label: "View progress", href: id => `/seller/${id}/generate` },
  needs_action: { label: "Fix", href: id => `/seller/${id}/generate` },
  review: { label: "Review", href: id => `/seller/${id}/review` },
  live: { label: "Manage", href: id => `/seller/${id}/review` },
};

export default function SellerHome() {
  const { data, error, loading, reload } = useApi<{ items: Row[] }>("/api/seller/products");
  const [demo, setDemo] = useDemoMode();
  // demo mode: the recorded pitcher is what the seller is about to add, so its finished listing is hidden
  const items = data?.items.filter(p => !(demo && p.id === DEMO_PRODUCT_ID));
  return (
    <div className="mx-auto max-w-5xl space-y-4 px-3 py-4 sm:px-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-[22px] font-extrabold tracking-tight">My products</h1>
          <p className="text-sm text-muted">Listings with a 3D model that buyers can place in their room.</p>
        </div>
        <div className="flex items-center gap-2">
          {!SHOWCASE && <button onClick={() => setDemo(!demo)} aria-pressed={demo}
            className={`h-12 rounded-xl px-4 text-sm font-bold ${demo ? "bg-ink text-white" : "border border-line bg-surface text-ink hover:bg-page"}`}>
            {demo ? "Demo on" : "Demo"}
          </button>}
          <Link href="/seller/new" className="grid h-12 place-items-center rounded-xl bg-brand px-5 text-sm font-bold text-white hover:bg-brand-dark">
            {SHOWCASE ? "+ Start the seller demo" : "+ Add a new product"}
          </Link>
        </div>
      </div>

      {demo && (
        <p className="rounded-2xl bg-ink px-4 py-3 text-sm text-white">
          <b>You&rsquo;re in demo mode.</b> {SHOWCASE
            ? "Follow a recorded 3D run. Your listing and changes stay in this browser tab."
            : "Each step replays a recorded run. Tap Demo on to leave."}
        </p>
      )}


      {loading && <div className="skeleton h-40 rounded-xl" />}
      {error && (
        <div className="rounded-2xl bg-surface p-8 text-center ring-1 ring-inset ring-card-line">
          <p className="font-semibold">Your products could not be loaded</p>
          <p className="mt-1 text-sm text-muted">The shop server did not answer. Check that it is running, then try again.</p>
          <button onClick={reload} className="mt-4 h-12 rounded-xl bg-brand px-5 text-sm font-bold text-white">Try again</button>
        </div>
      )}
      {items && items.length === 0 && (
        <div className="rounded-2xl bg-surface p-10 text-center ring-1 ring-inset ring-card-line">
          <p className="font-semibold">No products yet</p>
          <p className="mt-1 text-sm text-muted">Add your first product: details, four photos, and the 3D model is built for you.</p>
        </div>
      )}
      {items && items.length > 0 && (
        <ul className="divide-y divide-line overflow-hidden rounded-2xl bg-surface ring-1 ring-inset ring-card-line">
          {items.map(p => {
            const st = STATUS[p.status] ?? STATUS.draft;
            return (
              <li key={p.id} className="flex items-center gap-3 p-3">
                <div className="h-16 w-16 shrink-0 overflow-hidden rounded-xl border border-line bg-surface">
                  {p.cover_url
                    // eslint-disable-next-line @next/next/no-img-element
                    ? <img src={p.cover_url} alt="" className="h-full w-full object-contain" />
                    : <div className="grid h-full place-items-center text-muted"><CubeIcon /></div>}
                </div>
                <div className="min-w-0 flex-1">
                  <p className="truncate text-sm font-semibold">{p.title}</p>
                  <p className="text-xs text-muted">
                    {rm(p.price)} · {p.stock} in stock · {p.size_mm ? sizeLine(p.size_mm) : "size not entered"}
                  </p>
                  <div className="mt-1.5 flex flex-wrap items-center gap-1.5">
                    {/* the button already says what to do with a draft, a review or a fix: only "Live" needs its own label */}
                    {p.status === "live" ? <span className={`rounded-lg px-2 py-0.5 text-[12.5px] font-semibold ${st.cls}`}>{st.label}</span>
                      : <span className="sr-only">{st.label}</span>}
                    {p.badge && <BadgeTag badge={p.badge} iconOnly />}
                  </div>
                </div>
                <Link href={NEXT[p.status]?.href(p.id) ?? `/seller/${p.id}/edit`}
                  className={`grid h-11 shrink-0 place-items-center rounded-xl px-3.5 text-[13px] font-semibold ${p.status === "needs_action" ? "bg-bad text-white hover:opacity-90" : "border border-line hover:border-ink"}`}>
                  {NEXT[p.status]?.label ?? "Open"}
                </Link>
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
