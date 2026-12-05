import { Suspense } from "react";
import { ColourPage } from "@/components/seller/ColourStep";

export default function Page() {
  return <Suspense fallback={null}><ColourPage /></Suspense>;
}
