import { Suspense } from "react";
import ProductView from "@/components/ProductView";

export default function ProductPage() {
  return <Suspense fallback={null}><ProductView /></Suspense>;
}
