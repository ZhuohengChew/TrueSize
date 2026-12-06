import { readFile } from "node:fs/promises";
import { Suspense } from "react";
import ProductView from "@/components/ProductView";
import { SHOWCASE, SHOWCASE_LISTING_ID } from "@/lib/showcase-mode";

export async function generateStaticParams() {
  const ids = [String(SHOWCASE_LISTING_ID)];
  if (SHOWCASE) {
    const catalogue = JSON.parse(await readFile("public/showcase/catalogue.json", "utf-8"));
    ids.push(...Object.keys(catalogue.products));
  }
  return ids.map(id => ({ id }));
}

export default function ProductPage() {
  return <Suspense fallback={null}><ProductView /></Suspense>;
}
