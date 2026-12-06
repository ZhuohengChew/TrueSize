import type { ReactNode } from "react";
import { SHOWCASE_LISTING_ID } from "@/lib/showcase-mode";

export function generateStaticParams() {
  return [{ id: String(SHOWCASE_LISTING_ID) }];
}

export default function Layout({ children }: { children: ReactNode }) {
  return children;
}
