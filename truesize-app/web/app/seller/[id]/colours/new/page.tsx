import { Suspense } from "react";
import { AddColour } from "@/components/seller/ColourStep";

export default function Page() {
  return <Suspense fallback={null}><AddColour /></Suspense>;
}
