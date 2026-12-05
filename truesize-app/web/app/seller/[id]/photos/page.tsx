import { Suspense } from "react";
import PhotoStep from "@/components/seller/PhotoStep";

export default function Page() {
  return <Suspense fallback={null}><PhotoStep /></Suspense>;
}
