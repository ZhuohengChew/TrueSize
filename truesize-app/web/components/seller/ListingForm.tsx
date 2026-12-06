"use client";
import { useParams, useRouter } from "next/navigation";
import { useState, type ReactNode } from "react";
import { send, useApi, type SellerProduct } from "@/lib/api";
import ColourPicker from "./ColourPicker";
import SizeReader, { type SizeMm } from "./SizeReader";
import { LoadState, Notice, SellerShell } from "./Steps";
import { SHOWCASE } from "@/lib/showcase-mode";
import { useDemoMode } from "@/lib/demo";
import { startDemoRun } from "@/lib/demo-api";
import demo from "@/public/demo/pitcher/demo.json";

type Unit = "cm" | "mm" | "m";
const TO_MM: Record<Unit, number> = { cm: 10, mm: 1, m: 1000 };
const FINISH_HELP: Record<string, string> = {
  matte: "No shine", glossy: "Shiny plastic or paint", metal: "Bare or polished metal",
  fabric: "Cloth, leather", wood: "Wood grain", glass: "Glass, ceramic glaze",
};

type Form = {
  title: string; category: string; price: string; stock: string; description: string;
  length: string; width: string; height: string; unit: Unit; finish: string;
};

const fromMm = (mm: number | null, unit: Unit) => (mm == null ? "" : String(+(mm / TO_MM[unit]).toFixed(2)));

function initial(p: SellerProduct | null, categories: string[]): Form {
  return {
    title: p?.title ?? "", category: p?.category ?? categories[0] ?? "", price: p && p.price > 0 ? String(p.price) : "",
    stock: p ? String(p.stock) : "1", description: p?.description ?? "",
    length: fromMm(p?.length_mm ?? null, "cm"), width: fromMm(p?.width_mm ?? null, "cm"), height: fromMm(p?.height_mm ?? null, "cm"),
    unit: "cm", finish: p?.finish ?? "matte",
  };
}

const num = (s: string) => (s.trim() === "" ? NaN : Number(s.replace(",", ".")));

function validate(f: Form) {
  const e: Partial<Record<keyof Form, string>> = {};
  if (!f.title.trim()) e.title = "Enter a product name.";
  if (!(num(f.price) > 0)) e.price = "Enter a price above 0.";
  if (!(Number.isInteger(num(f.stock)) && num(f.stock) >= 0)) e.stock = "Enter a whole number, 0 or more.";
  (["length", "width", "height"] as const).forEach(k => {
    const mm = num(f[k]) * TO_MM[f.unit];
    if (!(mm > 0)) e[k] = "Enter a number above 0.";
    else if (mm > 5000) e[k] = "The largest size is 5 m.";
    else if (mm < 1) e[k] = "The smallest size is 1 mm.";
  });
  return e;
}

function Field({ label, error, hint, children, htmlFor }: { label: string; error?: string; hint?: string; children: ReactNode; htmlFor: string }) {
  return (
    <div>
      <label htmlFor={htmlFor} className="mb-1 block text-sm font-semibold">{label}</label>
      {children}
      {error ? <p className="mt-1 text-xs text-bad" role="alert">{error}</p> : hint ? <p className="mt-1 text-xs text-muted">{hint}</p> : null}
    </div>
  );
}

const input = (bad?: string, ask?: boolean) =>
  `h-12 w-full rounded-xl border bg-surface px-3.5 text-[15px] outline-none focus:border-ink ${bad ? "border-bad" : ask ? "border-2 border-ink" : "border-line"}`;

function FormBody({ product, categories, finishes }: { product: SellerProduct | null; categories: string[]; finishes: string[] }) {
  const router = useRouter();
  const [f, setF] = useState<Form>(() => initial(product, categories));
  const [touched, setTouched] = useState(false);
  const [saving, setSaving] = useState(false);
  const [failure, setFailure] = useState<string | null>(null);
  const [sizeSource, setSizeSource] = useState<"typed" | "label">(product?.size_source === "label" ? "label" : "typed");
  const [asking, setAsking] = useState<string[]>([]);
  // the colour of the product in its own photos (optional); more colours are added on the review page
  const [colourName, setColourName] = useState(product?.colour_name ?? "");
  const [colourHex, setColourHex] = useState<string | null>(product?.colour_hex ?? null);
  const errors = touched ? validate(f) : {};
  const set = <K extends keyof Form>(k: K, v: Form[K]) => setF(s => ({ ...s, [k]: v }));
  const setDim = (k: "length" | "width" | "height", v: string) => { set(k, v); setSizeSource("typed"); };
  const applySize = (s: SizeMm, source: "label" | "typed", finish: string | null) => {
    setF(x => ({
      ...x, length: fromMm(s.length_mm, x.unit), width: fromMm(s.width_mm, x.unit), height: fromMm(s.height_mm, x.unit),
      finish: finish && finishes.includes(finish) ? finish : x.finish,
    }));
    setSizeSource(source);
    setAsking([]);
  };

  const [demoOn] = useDemoMode();
  // demo mode: one click fills every field with the recorded pitcher listing; the seller still adds the photos
  const fillDemo = () => {
    const d = demo.product;
    setF(x => ({
      ...x, title: d.title, category: categories.includes(d.category) ? d.category : x.category, price: String(d.price),
      stock: String(d.stock), description: d.description, unit: "cm", finish: finishes.includes(d.finish) ? d.finish : x.finish,
      length: fromMm(d.size_mm.length, "cm"), width: fromMm(d.size_mm.width, "cm"), height: fromMm(d.size_mm.height, "cm"),
    }));
    setColourName(d.colour_name); setColourHex(d.colour_hex); setSizeSource("typed"); setAsking([]); setFailure(null);
  };

  const save = async () => {
    setTouched(true);
    if (Object.keys(validate(f)).length) { setFailure("Some fields need fixing. They are marked below."); return; }
    setSaving(true); setFailure(null);
    const k = TO_MM[f.unit];
    const body = {
      title: f.title.trim(), category: f.category, price: num(f.price), stock: num(f.stock), description: f.description,
      length_mm: num(f.length) * k, width_mm: num(f.width) * k, height_mm: num(f.height) * k, finish: f.finish,
      size_source: sizeSource, colour_name: colourName.trim(), colour_hex: colourHex ?? "",
    };
    try {
      const saved = product
        ? await send<SellerProduct>("PATCH", `/api/seller/products/${product.id}`, body)
        : await send<SellerProduct>("POST", "/api/seller/products", body);
      if (!SHOWCASE && demoOn && !product) startDemoRun(saved.id);  // demo mode: the recorded run answers for this listing
      // first time through: on to the photos. Later edits: back to where the listing stands.
      router.push(saved.model ? `/seller/${saved.id}/review` : `/seller/${saved.id}/photos`);
    } catch (e) {
      setFailure((e as Error).message); setSaving(false);
    }
  };

  const sizeChanged = !!product?.model && (
    Math.abs(num(f.length) * TO_MM[f.unit] - (product.length_mm ?? 0)) > 0.05 ||
    Math.abs(num(f.width) * TO_MM[f.unit] - (product.width_mm ?? 0)) > 0.05 ||
    Math.abs(num(f.height) * TO_MM[f.unit] - (product.height_mm ?? 0)) > 0.05);

  return (
    <form noValidate onSubmit={e => { e.preventDefault(); save(); }} className="space-y-3">
      {failure && <Notice tone="error">{failure}</Notice>}
      {demoOn && !product && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl bg-ink px-4 py-3 text-white">
          <p className="text-sm"><b>Demo mode.</b> Fill every field with the pitcher listing in one click.</p>
          <button type="button" onClick={fillDemo} className="h-10 rounded-xl bg-white px-4 text-sm font-bold text-ink">Fill demo listing</button>
        </div>
      )}
      <fieldset disabled={SHOWCASE} className="space-y-3">
      <section className="space-y-4 rounded-2xl bg-surface p-4 ring-1 ring-inset ring-card-line">
        <h2 className="text-[17px] font-bold">Basic information</h2>
        <Field label="Product name" htmlFor="title" error={errors.title}>
          <input id="title" value={f.title} maxLength={120} onChange={e => set("title", e.target.value)} className={input(errors.title)} placeholder="Example: Oak side table, round, 40 cm" />
        </Field>
        <div className="grid gap-4 sm:grid-cols-3">
          <Field label="Category" htmlFor="category">
            <select id="category" value={f.category} onChange={e => set("category", e.target.value)} className={input()}>
              {categories.map(c => <option key={c}>{c}</option>)}
            </select>
          </Field>
          <Field label="Price (RM)" htmlFor="price" error={errors.price}>
            <input id="price" inputMode="decimal" value={f.price} onChange={e => set("price", e.target.value)} className={input(errors.price)} placeholder="0.00" />
          </Field>
          <Field label="Stock" htmlFor="stock" error={errors.stock}>
            <input id="stock" inputMode="numeric" value={f.stock} onChange={e => set("stock", e.target.value)} className={input(errors.stock)} />
          </Field>
        </div>
        <Field label="Description" htmlFor="description" hint="Material, colour, what is in the box.">
          <textarea id="description" value={f.description} maxLength={5000} onChange={e => set("description", e.target.value)} rows={5}
            className="w-full rounded-xl border border-line bg-surface px-3.5 py-2.5 text-[15px] outline-none focus:border-ink" />
        </Field>
        <fieldset>
          <legend className="mb-1 text-sm font-semibold">Colour <span className="font-normal text-muted">(optional)</span></legend>
          <p className="mb-2 text-xs text-muted">The colour in your photos. You can add more colours later, on the review page.</p>
          <input aria-label="Colour name" value={colourName} maxLength={60} onChange={e => setColourName(e.target.value)}
            className={`${input()} mb-2`} placeholder="Colour name, for example Tan" />
          <ColourPicker idPrefix="listing" value={colourHex} photoHex={product?.photo_hex}
            onPick={(h, n) => { setColourHex(h); if (n && !colourName.trim()) setColourName(n); }} />
        </fieldset>
      </section>

      <section className="space-y-4 rounded-2xl bg-surface p-4 ring-1 ring-inset ring-card-line">
        <div>
          <h2 className="text-[17px] font-bold">Real size</h2>
          <p className="mt-1 text-sm text-muted">
            Measure the product with a ruler or tape. Buyers will see it in their room at exactly this size, so photos alone are not enough.
          </p>
        </div>
        {!SHOWCASE && <SizeReader title={f.title} description={f.description} productId={product?.id} onUse={applySize} onConflicts={setAsking} />}
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
          <Field label="Length" htmlFor="length" error={errors.length} hint="Longer side on the floor">
            <input id="length" inputMode="decimal" value={f.length} onChange={e => setDim("length", e.target.value)} className={input(errors.length, asking.includes("length"))} />
          </Field>
          <Field label="Width" htmlFor="width" error={errors.width} hint="Shorter side on the floor">
            <input id="width" inputMode="decimal" value={f.width} onChange={e => setDim("width", e.target.value)} className={input(errors.width, asking.includes("width"))} />
          </Field>
          <Field label="Height" htmlFor="height" error={errors.height} hint="Floor to the top">
            <input id="height" inputMode="decimal" value={f.height} onChange={e => setDim("height", e.target.value)} className={input(errors.height, asking.includes("height"))} />
          </Field>
          <Field label="Unit" htmlFor="unit">
            <select id="unit" value={f.unit} onChange={e => set("unit", e.target.value as Unit)} className={input()}>
              <option value="cm">cm</option><option value="mm">mm</option><option value="m">m</option>
            </select>
          </Field>
        </div>
        {sizeChanged && (
          <Notice tone="info">Saving a new size rebuilds the 3D model to match it. This takes a second and does not need new photos.</Notice>
        )}
        <fieldset>
          <legend className="mb-2 text-sm font-semibold">Surface finish</legend>
          <div className="flex flex-wrap gap-2">
            {finishes.map(x => (
              <label key={x} className={`cursor-pointer rounded-[10px] border bg-surface px-3 py-2 text-sm ${f.finish === x ? "border-ink ring-1 ring-inset ring-ink" : "border-line hover:border-ink"}`}>
                <input type="radio" name="finish" value={x} checked={f.finish === x} onChange={() => set("finish", x)} className="sr-only" />
                <span className="block font-semibold capitalize">{x}</span>
                <span className="block text-xs text-muted">{FINISH_HELP[x]}</span>
              </label>
            ))}
          </div>
          <p className="mt-2 text-xs text-muted">Sets how the 3D model reflects light, so it does not look too dark or too shiny.</p>
        </fieldset>
      </section>

      </fieldset>
      <div className="flex justify-end gap-3 pb-6">
        <button type="button" onClick={() => router.push(product?.model ? `/seller/${product.id}/review` : "/seller")}
          className="h-11 rounded-xl border border-line bg-surface px-5 text-sm font-semibold">Cancel</button>
        <button type="submit" disabled={saving} className="h-12 rounded-xl bg-brand px-6 text-sm font-bold text-white hover:bg-brand-dark disabled:opacity-60">
          {saving ? "Saving…" : product?.model ? "Save changes" : "Save and add photos"}
        </button>
      </div>
    </form>
  );
}

export function NewListing() {
  const { data, error, loading, reload } = useApi<{ categories: string[]; finishes: string[] }>("/api/seller/options");
  if (!data) return <LoadState loading={loading} error={error} onRetry={reload} />;
  return (
    <SellerShell current="details" product={null} title="Add a new product" sub={SHOWCASE ? "Try the recorded pitcher listing. Run TrueSize locally to add your own listing." : "Step 1 of 4. Tell buyers what it is and how big it really is."}>
      <FormBody product={null} categories={data.categories} finishes={data.finishes} />
    </SellerShell>
  );
}

export function EditListing() {
  const { id } = useParams<{ id: string }>();
  const { data, error, loading, reload } = useApi<SellerProduct>(`/api/seller/products/${id}`);
  if (!data) return <LoadState loading={loading} error={error} onRetry={reload} />;
  return (
    <SellerShell current="details" product={data} title="Product details" sub="Change the listing text, the real size or the finish.">
      <FormBody key={data.id} product={data} categories={data.options.categories} finishes={data.options.finishes} />
    </SellerShell>
  );
}
