import { Suspense } from "react";
import ArAppView from "@/components/ArAppView";

export default function ArAppPage() {
  return <Suspense fallback={null}><ArAppView /></Suspense>;
}
