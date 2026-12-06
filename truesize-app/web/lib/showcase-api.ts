import type { FitSpace } from "./api";
import { publishedDemo } from "./demo-api";
import { showcaseFit } from "./showcase-fit";
import { LOCAL_ONLY } from "./showcase-mode";

import { loadCatalogue } from "./showcase-catalogue";

export async function showcaseAnswer(method: string, path: string, body?: unknown) {
  if (method === "GET" && path === "/api/status") return { public_url: null, ok: true };
  const url = new URL(path, "https://showcase.invalid");
  const { pathname } = url;
  const data = await loadCatalogue();
  const published = publishedDemo();
  if (method === "GET" && pathname === "/api/categories") {
    return { items: data.categories.map(c => ({ ...c, count: c.count + Number(published?.category === c.name) })) };
  }
  if (method === "GET" && pathname === "/api/products") {
    const words = (url.searchParams.get("q") ?? "").trim().toLowerCase().split(/\s+/);
    const category = url.searchParams.get("category");
    const cards = [...data.cards];
    if (published?.model) {
      const { id, title, category, price, sold, cover_url, badge, model } = published;
      cards.unshift({ id, title, category, price, sold, cover_url, badge, has_3d: true,
        size_mm: [model.length_mm, model.width_mm, model.height_mm] });
    }
    return { items: cards.filter(p => (!category || p.category === category) && words.every(word => p.title.toLowerCase().includes(word))) };
  }
  const route = pathname.match(/^\/api\/products\/(\d+)(\/fit)?$/);
  if (route) {
    const id = Number(route[1]);
    const product = published?.id === id ? published : data.products[id];
    if (!product) throw Object.assign(new Error("Product not found"), { status: 404 });
    if (method === "GET" && !route[2]) return product;
    if (method === "POST" && route[2]) {
      const { space_mm, variant_id } = (body ?? {}) as { space_mm?: FitSpace; variant_id?: number | null };
      const option = variant_id == null ? product : product.variants.find(v => v.id === variant_id);
      if (!option?.model || !option.stated_mm) throw new Error("This model has no size to check.");
      if (!space_mm) throw new Error("Type the dimensions to check your space.");
      const { length_mm, width_mm, height_mm } = option.model;
      return showcaseFit(space_mm, [length_mm, width_mm, height_mm], data.clearanceMm);
    }
  }
  throw new Error(LOCAL_ONLY);
}
