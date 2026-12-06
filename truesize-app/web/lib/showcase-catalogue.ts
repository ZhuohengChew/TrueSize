import type { Product, ProductCard } from "./api";

type Catalogue = {
  cards: ProductCard[];
  categories: { name: string; count: number }[];
  products: Record<number, Product>;
  sellerOptions: { categories: string[]; finishes: string[] };
  clearanceMm: number;
};

let catalogue: Promise<Catalogue> | undefined;
export function loadCatalogue() {
  return catalogue ??= fetch("/showcase/catalogue.json").then(response => {
    if (!response.ok) throw new Error("The demo catalogue could not be loaded.");
    return response.json() as Promise<Catalogue>;
  }).catch(error => { catalogue = undefined; throw error; });
}
