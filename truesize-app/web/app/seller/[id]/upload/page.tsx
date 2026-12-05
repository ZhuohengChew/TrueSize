import { Suspense } from "react";
import UploadStep from "@/components/seller/UploadStep";

export default function Page() {
  return <Suspense fallback={null}><UploadStep /></Suspense>;
}
