import { Suspense } from "react";
import ReviewStep from "@/components/seller/ReviewStep";

export default function Page() {
  return <Suspense fallback={null}><ReviewStep /></Suspense>;
}
