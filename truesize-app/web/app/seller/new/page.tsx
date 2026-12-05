import { Suspense } from "react";
import { NewListing } from "@/components/seller/ListingForm";

export default function Page() {
  return <Suspense fallback={null}><NewListing /></Suspense>;
}
