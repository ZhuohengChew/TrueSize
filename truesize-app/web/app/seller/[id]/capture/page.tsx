import { Suspense } from "react";
import CaptureStep from "@/components/seller/CaptureStep";

export default function Page() {
  return <Suspense fallback={null}><CaptureStep /></Suspense>;
}
