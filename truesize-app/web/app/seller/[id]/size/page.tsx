import { Suspense } from "react";
import SizeStep from "@/components/seller/SizeStep";

export default function Page() {
  return <Suspense fallback={null}><SizeStep /></Suspense>;
}
