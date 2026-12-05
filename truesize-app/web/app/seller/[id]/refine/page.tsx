import { Suspense } from "react";
import RefineStudio from "@/components/seller/RefineChat";

export default function Page() {
  return <Suspense fallback={null}><RefineStudio /></Suspense>;
}
