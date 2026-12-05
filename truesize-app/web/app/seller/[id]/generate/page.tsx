import { Suspense } from "react";
import GenerateStep from "@/components/seller/GenerateStep";

export default function Page() {
  return <Suspense fallback={null}><GenerateStep /></Suspense>;
}
