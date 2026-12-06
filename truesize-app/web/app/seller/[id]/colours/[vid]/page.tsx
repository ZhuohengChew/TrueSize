import { Suspense } from "react";
import { ColourPage } from "@/components/seller/ColourStep";

export function generateStaticParams() {
  return [{ vid: "0" }];
}

export default function Page() {
  return <Suspense fallback={null}><ColourPage /></Suspense>;
}
