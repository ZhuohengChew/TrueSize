import { Suspense } from "react";
import { EditListing } from "@/components/seller/ListingForm";

export default function Page() {
  return <Suspense fallback={null}><EditListing /></Suspense>;
}
